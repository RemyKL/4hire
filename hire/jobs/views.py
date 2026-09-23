import re

from django.core.paginator import Paginator
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET

from .forms import JobSearchForm
from .models import Job, Skill


@require_GET
def skill_search(request):
    query = request.GET.get('q', '').strip()[:80]
    if not query:
        return JsonResponse({'results': [], 'has_more': False})
    selected = [int(value) for value in request.GET.getlist('selected')
                if value.isascii() and value.isdigit() and len(value) < 19]
    matches = list(Skill.objects.filter(name__iregex=re.escape(query))
                   .exclude(pk__in=selected).values('id', 'name')[:11])
    return JsonResponse({'results': matches[:10], 'has_more': len(matches) > 10})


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
