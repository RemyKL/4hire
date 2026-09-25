from django.http import JsonResponse
from django.shortcuts import render

from .forms import JobSearchForm

from .models import Job, Skill

# Create your views here.

def jobs_list(request):
    form = JobSearchForm(request.GET)
    jobs = Job.objects.prefetch_related('skills').all()

    if form.is_valid():
        filters = form.cleaned_data

        if filters["title"]:
            jobs = jobs.filter(title__icontains=filters["title"])

        if filters["company"]:
            jobs = jobs.filter(company__icontains=filters["company"])

        if filters["salary_minimum"] is not None:
            jobs = jobs.filter(
                salary_maximum__gte=filters["salary_minimum"]
            )

        if filters["salary_maximum"] is not None:
            jobs = jobs.filter(
                salary_minimum__lte=filters["salary_maximum"]
            )

        if filters["work_type"] == "remote":
            jobs = jobs.filter(remote=True)
        elif filters["work_type"] == "on-site":
            jobs = jobs.filter(remote=False)

        if filters["visa_sponsorship"] == "yes":
            jobs = jobs.filter(visa_sponsorship=True)
        elif filters["visa_sponsorship"] == "no":
            jobs = jobs.filter(visa_sponsorship=False)

        if filters["city"]:
            jobs = jobs.filter(city__icontains=filters["city"])

        if filters["region"]:
            jobs = jobs.filter(region__icontains=filters["region"])

        if filters["country"]:
            jobs = jobs.filter(country__icontains=filters["country"])

        for skill in filters["skills"]:
            jobs = jobs.filter(skills=skill)

    else:
        jobs = Job.objects.none()


    selected_skills = form.cleaned_data.get(
        "skills",
        Skill.objects.none(),
    )

    return render(request, "jobs/list.html", {
        "jobs": jobs.distinct(),
        "form": form,
        "selected_skills": selected_skills,
    })

def skill_search(request):
    query = request.GET.get('q', '').strip()

    if not query:
        return JsonResponse({"skills": []})

    skills = Skill.objects.filter(name__icontains=query).order_by('name')[:10]

    return JsonResponse({"skills": [{"id": skill.id, "name": skill.name} for skill in skills]})