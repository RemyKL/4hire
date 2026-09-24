import re

from django.core.paginator import Paginator
from django.contrib import messages
from django.db import transaction
from django.db.models import Case, IntegerField, Q, Value, When
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from .forms import JobForm, JobSearchForm, SkillNameForm
from .models import Job, Skill
from .permissions import can_create_skills, recruiter_required
from .skill_names import normalize_skill_name, skill_name_key


@require_GET
def skill_search(request):
    query = normalize_skill_name(request.GET.get('q', ''))[:80]
    if not query:
        return JsonResponse({'results': [], 'has_more': False, 'exact_match': False})
    selected = [int(value) for value in request.GET.getlist('selected')
                if value.isascii() and value.isdigit() and len(value) < 19]
    key = skill_name_key(query)
    matches = list(Skill.objects.filter(name_key__contains=key)
                   .exclude(pk__in=selected)
                   .annotate(exact_rank=Case(When(name_key=key, then=Value(0)),
                                             default=Value(1), output_field=IntegerField()))
                   .order_by('exact_rank', 'name', 'pk').values('id', 'name')[:11])
    return JsonResponse({
        'results': matches[:10], 'has_more': len(matches) > 10,
        'exact_match': Skill.objects.filter(name_key=key).exists(),
    })


@require_POST
def skill_create(request):
    if not can_create_skills(request.user):
        return JsonResponse({'error': 'Only recruiters and authorized administrators can add skills.'}, status=403)
    form = SkillNameForm(request.POST)
    if not form.is_valid():
        return JsonResponse({'error': form.errors['name'][0]}, status=400)
    name = form.cleaned_data['name']
    # A unique normalized key also prevents duplicates from simultaneous requests.
    skill, created = Skill.objects.get_or_create(
        name_key=skill_name_key(name), defaults={'name': name},
    )
    return JsonResponse({'skill': {'id': skill.pk, 'name': skill.name}}, status=201 if created else 200)


def job_list(request):
    form = JobSearchForm(request.GET)
    page_obj = None
    if form.is_valid():
        filters = form.cleaned_data
        jobs = Job.objects.filter(is_active=True).prefetch_related('skills')
        # SQLite LIKE folds ASCII only. Django's regex lookup handles accented
        # case pairs too; escaping keeps the user's search literal, not regex.
        if filters['title']:
            jobs = jobs.filter(title__iregex=re.escape(filters['title']))
        if filters['location']:
            location = re.escape(filters['location'])
            jobs = jobs.filter(
                Q(city__iregex=location) | Q(region__iregex=location)
                | Q(country__iregex=location)
            )
        # Separate filters require each selected skill, rather than any one skill.
        for skill in filters['skills']:
            jobs = jobs.filter(skills=skill)
        if filters['salary_min'] is not None:
            jobs = jobs.filter(salary_max__gte=filters['salary_min'])
        if filters['salary_max'] is not None:
            jobs = jobs.filter(salary_min__lte=filters['salary_max'])
        if filters['work_arrangement']:
            jobs = jobs.filter(work_arrangement=filters['work_arrangement'])
        if filters['visa_sponsorship']:
            jobs = jobs.filter(visa_sponsorship=filters['visa_sponsorship'] == 'yes')
        page_obj = Paginator(jobs, 10).get_page(request.GET.get('page'))

    # QueryDict preserves repeated skill parameters when encoding page links.
    query = request.GET.copy()
    query.pop('page', None)
    return render(request, 'jobs/job_list.html', {
        'form': form,
        'page_obj': page_obj,
        'filter_query': query.urlencode(),
        'selected_skills': form.cleaned_data.get('skills', []),
    })


@recruiter_required
@require_GET
def my_jobs(request):
    jobs = Job.objects.filter(posted_by=request.user).prefetch_related('skills')
    return render(request, 'jobs/my_jobs.html', {
        'page_obj': Paginator(jobs, 10).get_page(request.GET.get('page')),
    })


@recruiter_required
@require_http_methods(['GET', 'POST'])
def job_create(request):
    return _job_form(request)


@recruiter_required
@require_http_methods(['GET', 'POST'])
def job_edit(request, job_id):
    job = get_object_or_404(Job, pk=job_id, posted_by=request.user)
    return _job_form(request, job)


def _job_form(request, job=None):
    initial = {}
    if job is None:
        profile = getattr(request.user, 'recruiter_profile', None)
        if profile:
            initial['company'] = profile.company
    form = JobForm(request.POST if request.method == 'POST' else None,
                   instance=job, initial=initial)
    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            saved_job = form.save(commit=False)
            if job is None:
                saved_job.posted_by = request.user
            saved_job.save()
            form.save_m2m()
        messages.success(request, 'Job updated.' if job else 'Job posted.')
        return redirect('jobs:mine')
    # ModelForm validation preserves submitted choices, including when another
    # field is invalid. On GET, load the saved skill relationships for the chips.
    selected_skills = (form.cleaned_data.get('skills', []) if form.is_bound
                       else job.skills.all() if job else [])
    return render(request, 'jobs/job_form.html', {
        'form': form, 'job': job, 'selected_skills': selected_skills,
        'can_create_skills': can_create_skills(request.user),
    })
