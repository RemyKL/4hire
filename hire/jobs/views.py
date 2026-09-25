from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import render

from accounts.models import UserRole

from .forms import JobSearchForm, JobForm, SkillCreationForm

from .models import Job, Skill

from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

def is_recruiter(user):
    return (user.is_authenticated and UserRole.objects.filter(user=user, role=UserRole.Role.RECRUITER).exists())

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

@login_required
def my_jobs(request):
    if not is_recruiter(request.user):
            return HttpResponseForbidden(
                "Only recruiters can post jobs."
            )
    user = request.user
    jobs = Job.objects.filter(posted_by=user)
    return render(request, "jobs/my_jobs.html", {"jobs": jobs})

@login_required
def edit_job(request, job_id):
    if not is_recruiter(request.user):
        return HttpResponseForbidden(
            "Only recruiters can post jobs."
        )
    job = get_object_or_404(Job, id=job_id, posted_by=request.user)
    if request.method == "POST":
        form = JobForm(request.POST, instance=job)
        selected_skills = Skill.objects.filter(id__in=request.POST.getlist("skills"))

        if form.is_valid():
            form.save()
            return redirect("jobs.my_jobs")
    else:
        selected_skills = job.skills.all()
        form = JobForm(instance=job)

    return render(request, "jobs/edit_job.html", {
        "form": form,
        "job": job,
        "selected_skills": selected_skills,
    })

@login_required
def post_job(request):
    if not is_recruiter(request.user):
        return HttpResponseForbidden(
            "Only recruiters can post jobs."
        )
    if request.method == "POST":
        form = JobForm(request.POST)
        selected_skills = Skill.objects.filter(id__in=request.POST.getlist("skills"))

        if form.is_valid():
            job = form.save(commit=False)
            job.posted_by = request.user
            job.save()
            form.save_m2m()
            return redirect("jobs.my_jobs")
    else:
        form = JobForm()
        selected_skills = Skill.objects.none()

    return render(request, "jobs/post_job.html", {
        "form": form,
        "selected_skills": selected_skills,
    })

@login_required
@require_POST
def create_skill(request):
    if not is_recruiter(request.user):
        return HttpResponseForbidden(
            "Only recruiters can post jobs."
        )
    form = SkillCreationForm(request.POST)

    if not form.is_valid():
        return JsonResponse({"errors": form.errors}, status=400)

    name = form.cleaned_data["name"]

    existing_skill = Skill.objects.filter(name__iexact=name).first()

    if existing_skill:
        skill = existing_skill
    else:
        skill = form.save()

    return JsonResponse({"skill": {"id": skill.id, "name": skill.name}})

@login_required
@require_POST
def delete_job(request, job_id):
    if not is_recruiter(request.user):
        return HttpResponseForbidden(
            "Only recruiters can delete jobs."
        )
    job = get_object_or_404(Job, id=job_id, posted_by=request.user)
    job.delete()
    return redirect("jobs.my_jobs")