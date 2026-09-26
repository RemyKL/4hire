import logging
from datetime import timedelta

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.mail import EmailMessage
from django.db import transaction
from django.db.models import Count, OuterRef, Q, Subquery
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache

from accounts.selectors import candidate_queryset
from jobs.permissions import recruiter_required
from accounts.models import RecruiterProfile
from .forms import EmailOutreachForm, MessageForm
from .models import Conversation, EmailOutreach, Message

logger = logging.getLogger(__name__)

# Caps how many outreach emails one recruiter can send per rolling day.
DAILY_EMAIL_LIMIT = 20


def user_conversations(user):
    return Conversation.objects.filter(Q(recruiter=user) | Q(candidate=user))


@login_required
@never_cache
def inbox(request):
    latest = Message.objects.filter(conversation=OuterRef('pk')).order_by('-created_at', '-pk')
    conversations = user_conversations(request.user).select_related('recruiter', 'candidate').annotate(
        unread=Count('messages', filter=Q(messages__read_at=None) & ~Q(messages__sender=request.user)),
        last_body=Subquery(latest.values('body')[:1]),
        last_at=Subquery(latest.values('created_at')[:1]),
    )
    return render(request, 'messaging/inbox.html', {
        'conversations': [(c, c.other_participant(request.user)) for c in conversations],
    })


@recruiter_required
@never_cache
def start(request, user_id):
    # Only candidates who currently allow recruiter access can be contacted.
    profile = get_object_or_404(candidate_queryset({}), user_id=user_id)
    candidate = profile.user
    existing = Conversation.objects.filter(recruiter=request.user, candidate=candidate).first()
    if existing:
        return redirect('messaging:thread', existing.pk)
    form = MessageForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            conversation, _ = Conversation.objects.get_or_create(recruiter=request.user, candidate=candidate)
            Message.objects.create(conversation=conversation, sender=request.user,
                                   body=form.cleaned_data['body'])
        return redirect('messaging:thread', conversation.pk)
    return render(request, 'messaging/start.html', {'form': form, 'candidate': candidate})


@login_required
@never_cache
def thread(request, conversation_id):
    # Non-participants get a 404 so conversation ids reveal nothing.
    conversation = get_object_or_404(
        user_conversations(request.user).select_related('recruiter', 'candidate'), pk=conversation_id)
    form = MessageForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            Message.objects.create(conversation=conversation, sender=request.user,
                                   body=form.cleaned_data['body'])
            conversation.save(update_fields=['updated_at'])
        return redirect('messaging:thread', conversation.pk)
    conversation.messages.filter(read_at=None).exclude(sender=request.user).update(read_at=timezone.now())
    return render(request, 'messaging/thread.html', {
        'conversation': conversation, 'form': form,
        'other': conversation.other_participant(request.user),
        'thread_messages': conversation.messages.select_related('sender'),
    })


@recruiter_required
@never_cache
def email_candidate(request, user_id):
    # Same visibility rule as messaging: hidden or inactive candidates cannot be contacted.
    profile = get_object_or_404(candidate_queryset({}), user_id=user_id)
    candidate, recruiter = profile.user, request.user
    sent_today = EmailOutreach.objects.filter(
        recruiter=recruiter, sent_at__gte=timezone.now() - timedelta(days=1)).count()
    context = {
        'candidate': candidate,
        'candidate_has_email': bool(candidate.email),
        'recruiter_has_email': bool(recruiter.email),
        'limit_reached': sent_today >= DAILY_EMAIL_LIMIT,
        'daily_limit': DAILY_EMAIL_LIMIT,
    }
    can_send = context['candidate_has_email'] and context['recruiter_has_email'] and not context['limit_reached']
    form = EmailOutreachForm(request.POST or None)
    if request.method == 'POST' and can_send and form.is_valid():
        outreach = form.save(commit=False)
        outreach.recruiter, outreach.candidate = recruiter, candidate
        body = render_to_string('messaging/email/outreach.txt', {
            'outreach': outreach, 'recruiter': recruiter, 'candidate': candidate,
            'recruiter_profile': RecruiterProfile.objects.filter(user=recruiter).first(),
            'inbox_url': request.build_absolute_uri(reverse('messaging:inbox')),
        })
        email = EmailMessage(subject=outreach.subject, body=body, from_email=settings.DEFAULT_FROM_EMAIL,
                             to=[candidate.email], reply_to=[recruiter.email])
        try:
            email.send()
        except Exception:
            logger.exception('Outreach email from user %s to user %s failed', recruiter.pk, candidate.pk)
            form.add_error(None, 'The email could not be sent. Please try again later.')
        else:
            outreach.save()
            messages.success(request, f'Email sent to {candidate.username}. Replies will go to {recruiter.email}.')
            return redirect('accounts.public_profile', candidate.pk)
    context.update(form=form, can_send=can_send)
    return render(request, 'messaging/email_form.html', context)
