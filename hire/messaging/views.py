from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.mail import EmailMessage
from django.db.models import Q
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.urls import reverse

from accounts.models import JobSeekerProfile, RecruiterProfile
from accounts.views import is_recruiter
from .forms import EmailOutreachForm, MessageForm
from .models import Conversation, EmailOutreach, Message


def user_conversations(user):
    return Conversation.objects.filter(Q(recruiter=user) | Q(candidate=user))


@login_required
def inbox(request):
    conversations = []
    for conversation in user_conversations(request.user).order_by('-updated_at'):
        conversations.append({
            'conversation': conversation,
            'other': conversation.other_participant(request.user),
            'last_message': conversation.messages.order_by('created_at').last(),
            'unread': conversation.messages.filter(read=False).exclude(sender=request.user).count(),
        })
    return render(request, 'messaging/inbox.html', {'conversations': conversations})


@login_required
def start(request, user_id):
    if not is_recruiter(request.user):
        return HttpResponseForbidden('Only recruiters can start conversations.')
    # Only candidates who allow recruiter access can be contacted.
    profile = get_object_or_404(JobSeekerProfile, user_id=user_id, visible_to_recruiters=True)
    candidate = profile.user
    existing = Conversation.objects.filter(recruiter=request.user, candidate=candidate).first()
    if existing:
        return redirect('messaging:thread', existing.id)
    if request.method == 'POST':
        form = MessageForm(request.POST)
        if form.is_valid():
            conversation = Conversation.objects.create(recruiter=request.user, candidate=candidate)
            message = form.save(commit=False)
            message.conversation = conversation
            message.sender = request.user
            message.save()
            return redirect('messaging:thread', conversation.id)
    else:
        form = MessageForm()
    return render(request, 'messaging/start.html', {'form': form, 'candidate': candidate})


@login_required
def thread(request, conversation_id):
    # Non-participants get a 404 so conversation ids reveal nothing.
    conversation = get_object_or_404(user_conversations(request.user), id=conversation_id)
    if request.method == 'POST':
        form = MessageForm(request.POST)
        if form.is_valid():
            message = form.save(commit=False)
            message.conversation = conversation
            message.sender = request.user
            message.save()
            conversation.save()  # bumps updated_at so the inbox shows it first
            return redirect('messaging:thread', conversation.id)
    else:
        form = MessageForm()
    conversation.messages.filter(read=False).exclude(sender=request.user).update(read=True)
    return render(request, 'messaging/thread.html', {
        'conversation': conversation,
        'form': form,
        'other': conversation.other_participant(request.user),
        'thread_messages': conversation.messages.order_by('created_at'),
    })


@login_required
def email_candidate(request, user_id):
    if not is_recruiter(request.user):
        return HttpResponseForbidden('Only recruiters can email candidates.')
    profile = get_object_or_404(JobSeekerProfile, user_id=user_id, visible_to_recruiters=True)
    candidate = profile.user
    recruiter = request.user
    can_send = bool(candidate.email) and bool(recruiter.email)
    if request.method == 'POST' and can_send:
        form = EmailOutreachForm(request.POST)
        if form.is_valid():
            outreach = form.save(commit=False)
            outreach.recruiter = recruiter
            outreach.candidate = candidate
            body = render_to_string('messaging/email/outreach.txt', {
                'outreach': outreach,
                'recruiter': recruiter,
                'recruiter_profile': RecruiterProfile.objects.filter(user=recruiter).first(),
                'inbox_url': request.build_absolute_uri(reverse('messaging:inbox')),
            })
            # reply_to sends the candidate's reply straight to the recruiter.
            email = EmailMessage(outreach.subject, body, None, [candidate.email],
                                 reply_to=[recruiter.email])
            try:
                email.send()
            except Exception as error:
                # Show the real reason (bad app password, no internet, ...) in the runserver console.
                print('Email to ' + candidate.username + ' failed:', error)
                messages.error(request, 'The email could not be sent. Please try again later.')
                return render(request, 'messaging/email_form.html', {
                    'form': form,
                    'candidate': candidate,
                })
            outreach.save()
            messages.success(request, 'Email sent to ' + candidate.username + '.')
            return redirect('accounts.public_profile', candidate.id)
    else:
        form = EmailOutreachForm()
    return render(request, 'messaging/email_form.html', {
        'form': form,
        'candidate': candidate,
    })
