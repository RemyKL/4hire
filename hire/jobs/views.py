from django.http import HttpResponseForbidden, JsonResponse, request
from django.shortcuts import render

from accounts.models import JobSeekerProfile, UserRole
from hire.location import GeocodingError, geocode_location, job_is_within_radius

from .forms import JobSearchForm, JobForm, SkillCreationForm

from .models import Job, Skill

from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from hire.location import (
    GeocodingError,
    geocode_location,
    job_is_within_radius,
    distance_in_miles,
)
import math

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

    jobs = jobs.distinct()
    commute_filter_active = False
    commute_filter_message = ""
    commute_radius = None

    latitude = request.GET.get("latitude")
    longitude = request.GET.get("longitude")
    distance = request.GET.get("distance")

    current_location_filter = None
    distance_filter_error = ""

    if any(value is not None for value in (latitude, longitude, distance)):
        try:
            latitude = float(latitude)
            longitude = float(longitude)
            distance = float(distance)

            if not all(math.isfinite(value) for value in (
                latitude, longitude, distance
            )):
                raise ValueError

            if not (-90 <= latitude <= 90):
                raise ValueError

            if not (-180 <= longitude <= 180):
                raise ValueError

            if distance <= 0:
                raise ValueError

            current_location_filter = (latitude, longitude, distance)
        except (TypeError, ValueError):
            distance_filter_error = "Enter a valid distance and location."

    if current_location_filter is not None:
        latitude, longitude, distance = current_location_filter

        jobs = [
            job
            for job in jobs
            if job.latitude is not None
            and job.longitude is not None
            and distance_in_miles(
                latitude,
                longitude,
                job.latitude,
                job.longitude,
            ) <= distance
        ]

    elif request.user.is_authenticated and not is_recruiter(request.user):
        profile = JobSeekerProfile.objects.filter(user=request.user).first()
        if profile and profile.commute_radius_miles is not None:
            commute_radius = profile.commute_radius_miles
            if (
                not profile.zip_code
                or profile.latitude is None
                or profile.longitude is None
            ):
                commute_filter_message = (
                    "Add a valid profile ZIP code to filter jobs by commute distance."
                )
            else:
                commute_filter_active = True
                jobs = [
                    job
                    for job in jobs
                    if job_is_within_radius(job, profile)
                ]

    selected_skills = form.cleaned_data.get(
        "skills",
        Skill.objects.none(),
    )

    map_jobs = [
        {
            "id": job.id,
            "title": job.title,
            "company": job.company,
            "address": ", ".join(
                part for part in (job.address, job.city, job.zip_code, job.region, job.country)
                if part
            ),
            "latitude": job.latitude,
            "longitude": job.longitude,
        }
        for job in jobs
        if not job.remote and job.latitude is not None and job.longitude is not None
    ]

    return render(request, "jobs/list.html", {
        "jobs": jobs,
        "form": form,
        "selected_skills": selected_skills,
        "commute_filter_active": commute_filter_active,
        "commute_filter_message": commute_filter_message,
        "commute_radius": commute_radius,
        "map_jobs": map_jobs,
        "use_map": request.GET.get("view") == "map",
        "distance_filter_value": (
            current_location_filter[2]
            if current_location_filter is not None
            else 50
        ),
        "distance_filter_error": distance_filter_error,
        "distance_filter_active": current_location_filter is not None,
        "distance_filter_latitude": (
            current_location_filter[0] if current_location_filter else None
        ),
        "distance_filter_longitude": (
            current_location_filter[1] if current_location_filter else None
        ),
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
        previous_location = (
            job.address,
            job.city,
            job.zip_code,
            job.region,
            job.country,
            job.remote,
        )

        if form.is_valid():
            saved_job = form.save(commit=False)
            current_location = (
                saved_job.address,
                saved_job.city,
                saved_job.zip_code,
                saved_job.region,
                saved_job.country,
                saved_job.remote,
            )

            if saved_job.remote:
                saved_job.latitude = None
                saved_job.longitude = None
            elif (
                current_location != previous_location
                or saved_job.latitude is None
                or saved_job.longitude is None
            ):
                try:
                    coordinates = geocode_location(
                        saved_job.city,
                        saved_job.region,
                        saved_job.country,
                        saved_job.zip_code,
                        address=saved_job.address,
                    )
                except GeocodingError as error:
                    form.add_error("address", str(error))
                else:
                    saved_job.latitude, saved_job.longitude = coordinates

            if not form.errors:
                saved_job.save()
                form.save_m2m()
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
            if job.remote:
                job.latitude = None
                job.longitude = None
            else:
                try:
                    coordinates = geocode_location(
                        job.city,
                        job.region,
                        job.country,
                        job.zip_code,
                        address=job.address,
                    )
                except GeocodingError as error:
                    form.add_error("address", str(error))
                else:
                    job.latitude, job.longitude = coordinates

            if not form.errors:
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
