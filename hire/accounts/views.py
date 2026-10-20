from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth import login as auth_login
from django.contrib.auth import logout as auth_logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.db import transaction
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_GET, require_POST

from jobs.models import Skill
from hire.location import GeocodingError, autocomplete_location, geocode_location

from .forms import CandidateSearchForm, ContactEmailForm, JobSeekerProfileForm, ProfileLinkForm, ProjectForm, RecruiterProfileForm, SignUpForm
from .models import JobSeekerProfile, Project, RecruiterProfile, SavedSearch, UserRole

User = get_user_model()


def is_recruiter(user):
    account_role = UserRole.objects.filter(user=user).first()
    return account_role is not None and account_role.role == UserRole.Role.RECRUITER


@require_GET
def location_suggestions(request):
    query = request.GET.get("q", "").strip()
    if len(query) > 255:
        return JsonResponse({"error": "Address search must be 255 characters or fewer."}, status=400)
    if len(query) < 3:
        return JsonResponse({"suggestions": []})
    try:
        suggestions = autocomplete_location(query)
    except GeocodingError as error:
        return JsonResponse({"error": str(error)}, status=503)
    return JsonResponse({"suggestions": suggestions})


def signup(request):
    if request.method == "POST":
        form = SignUpForm(request.POST)
        if form.is_valid():
            role = form.cleaned_data["role"]
            coordinates = None
            if role == UserRole.Role.JOB_SEEKER:
                try:
                    coordinates = geocode_location(
                        form.cleaned_data["city"],
                        form.cleaned_data["region"],
                        form.cleaned_data["country"],
                        form.cleaned_data["zip_code"],
                        address=form.cleaned_data["address"],
                    )
                except GeocodingError as error:
                    form.add_error("address", str(error))

            if not form.errors:
                with transaction.atomic():
                    user = form.save()
                    UserRole.objects.create(user=user, role=role)
                    if role == UserRole.Role.JOB_SEEKER:
                        JobSeekerProfile.objects.create(
                            user=user,
                            headline=form.cleaned_data["headline"],
                            education=form.cleaned_data["education"],
                            work_experience=form.cleaned_data["work_experience"],
                            address=form.cleaned_data["address"],
                            city=form.cleaned_data["city"],
                            zip_code=form.cleaned_data["zip_code"],
                            region=form.cleaned_data["region"],
                            country=form.cleaned_data["country"],
                            latitude=coordinates[0],
                            longitude=coordinates[1],
                        )
                auth_login(request, user)
                return redirect("accounts.profile")
    elif request.method == "GET":
        form = SignUpForm()

    return render(request, "accounts/signup.html", {"form": form})


def login(request):
    if request.method == "POST":
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            UserRole.objects.get_or_create(user=user)
            auth_login(request, user)
            return redirect("home.index")
    elif request.method == "GET":
        form = AuthenticationForm(request)

    return render(request, "accounts/login.html", {"form": form})


@login_required
@require_POST
def logout(request):
    auth_logout(request)
    return redirect("home.index")


@login_required
def profile(request):
    recruiter_view = is_recruiter(request.user)
    if recruiter_view:
        profile_model = RecruiterProfile
        form_class = RecruiterProfileForm
        template_name = "accounts/recruiter_profile_form.html"
    else:
        profile_model = JobSeekerProfile
        form_class = JobSeekerProfileForm
        template_name = "accounts/profile_form.html"

    existing_profile = profile_model.objects.filter(user=request.user).first()

    if existing_profile and not recruiter_view:
        projects = existing_profile.projects.all()
        selected_skills = existing_profile.skills.all()
    else:
        projects = Project.objects.none()
        selected_skills = Skill.objects.none()

    previous_location = None
    if existing_profile and not recruiter_view:
        previous_location = (
            existing_profile.address,
            existing_profile.city,
            existing_profile.zip_code,
            existing_profile.region,
            existing_profile.country,
        )

    link_form = ProfileLinkForm()
    if request.method == "POST" and not recruiter_view and request.POST.get("action") == "add_link":
        existing_profile = get_object_or_404(JobSeekerProfile, user=request.user)
        form = form_class(instance=existing_profile)
        link_form = ProfileLinkForm(request.POST)
        if link_form.is_valid():
            links = existing_profile.links.splitlines()
            links.append(link_form.cleaned_data["link"])
            existing_profile.links = "\n".join(links)
            existing_profile.save(update_fields=["links"])
            return redirect("accounts.profile")
    elif request.method == "POST":
        form = form_class(request.POST, instance=existing_profile)
        if form.is_valid():
            saved_profile = form.save(commit=False)
            saved_profile.user = request.user
            if not recruiter_view:
                current_location = (
                    saved_profile.address,
                    saved_profile.city,
                    saved_profile.zip_code,
                    saved_profile.region,
                    saved_profile.country,
                )
                location_changed = current_location != previous_location
                coordinates = (saved_profile.latitude, saved_profile.longitude)

                if location_changed or any(value is None for value in coordinates):
                    try:
                        coordinates = geocode_location(
                            saved_profile.city,
                            saved_profile.region,
                            saved_profile.country,
                            saved_profile.zip_code,
                            address=saved_profile.address,
                        )
                    except GeocodingError as error:
                        form.add_error("address", str(error))

                if not form.errors:
                    saved_profile.latitude, saved_profile.longitude = coordinates
                    saved_profile.save()
                    form.save_m2m()
                    return redirect("accounts.profile")
            else:
                saved_profile.save()
                return redirect("accounts.profile")
    else:
        form = form_class(instance=existing_profile)

    profile_links = existing_profile.links.splitlines() if existing_profile and not recruiter_view else []
    return render(request, template_name, {
        "form": form, "projects": projects, "selected_skills": selected_skills,
        "link_form": link_form, "profile_links": profile_links,
    })


@login_required
@require_POST
def delete_profile_link(request):
    profile = get_object_or_404(JobSeekerProfile, user=request.user)
    links = profile.links.splitlines()
    link = request.POST.get("link", "")
    if link in links:
        links.remove(link)
        profile.links = "\n".join(links)
        profile.save(update_fields=["links"])
    return redirect("accounts.profile")


@login_required
def contact_email(request):
    form = ContactEmailForm(request.POST or None, instance=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("accounts.profile")
    return render(request, "accounts/contact_email.html", {
        "form": form, "recruiter_view": is_recruiter(request.user),
    })


@login_required
def people(request):
    recruiter_view = is_recruiter(request.user)
    people = User.objects.select_related(
        "account_role",
        "jobseekerprofile",
        "recruiter_profile",
    ).exclude(pk=request.user.pk)

    if recruiter_view:
        people = people.filter(
            Q(account_role__role=UserRole.Role.RECRUITER)
            | Q(jobseekerprofile__visible_to_recruiters=True)
        )

    people = people.order_by("username", "pk")

    return render(
        request,
        "accounts/people.html",
        {"people": people, "is_recruiter": recruiter_view},
    )


@login_required
def public_profile(request, user_id):
    person = get_object_or_404(
        User.objects.select_related(
            "account_role",
            "jobseekerprofile",
            "recruiter_profile",
        ),
        pk=user_id,
    )
    account_role = getattr(person, "account_role", None)
    role = account_role.role if account_role else UserRole.Role.JOB_SEEKER

    if role == UserRole.Role.RECRUITER:
        profile = getattr(person, "recruiter_profile", None)
        return render(
            request,
            "accounts/public_profile.html",
            {
                "person": person,
                "profile": profile,
                "is_recruiter_profile": True,
            },
        )

    profiles = JobSeekerProfile.objects.select_related("user").filter(user=person)
    if is_recruiter(request.user):
        profiles = profiles.filter(visible_to_recruiters=True)

    profile = get_object_or_404(profiles)
    return render(
        request,
        "accounts/public_profile.html",
        {
            "person": person,
            "profile": profile,
            "is_recruiter_profile": False,
        },
    )


def filter_candidates(city, region, country, projects, skills):
    """Visible job seekers matching the candidate search filters."""
    candidates = User.objects.select_related("account_role", "jobseekerprofile").filter(
        account_role__role=UserRole.Role.JOB_SEEKER,
        jobseekerprofile__visible_to_recruiters=True,
    )
    if projects:
        candidates = candidates.filter(
            Q(jobseekerprofile__projects__name__icontains=projects) |
            Q(jobseekerprofile__projects__description__icontains=projects)
        )
    if city:
        candidates = candidates.filter(jobseekerprofile__city__icontains=city)
    if region:
        candidates = candidates.filter(jobseekerprofile__region__icontains=region)
    if country:
        candidates = candidates.filter(jobseekerprofile__country__icontains=country)
    for skill in skills:
        candidates = candidates.filter(jobseekerprofile__skills=skill)
    return candidates.distinct().order_by("username", "pk")


def saved_search_matches(search):
    return filter_candidates(search.city, search.region, search.country, search.projects, search.skills.all())


def new_matches(search):
    return saved_search_matches(search).exclude(pk__in=search.seen_candidates.all())


@login_required
def candidates(request):
    if not is_recruiter(request.user):
        return redirect("accounts.people")

    form = CandidateSearchForm(request.GET)
    skills = Skill.objects.none()
    if form.is_valid():
        skills = form.cleaned_data.get("skills", Skill.objects.none())
        candidates = filter_candidates(
            form.cleaned_data.get("city"),
            form.cleaned_data.get("region"),
            form.cleaned_data.get("country"),
            form.cleaned_data.get("projects"),
            skills,
        )
    else:
        candidates = filter_candidates("", "", "", "", [])

    return render(request, "accounts/candidates.html", {"candidates": candidates, "form": form, "selected_skills": skills})


@login_required
@require_POST
def save_search(request):
    if not is_recruiter(request.user):
        return redirect("accounts.people")
    form = CandidateSearchForm(request.POST)
    name = request.POST.get("name", "").strip()
    if not form.is_valid() or not name:
        messages.error(request, "Give the search a name to save it.")
        return redirect("accounts.candidates")
    search = SavedSearch.objects.create(
        recruiter=request.user,
        name=name[:100],
        city=form.cleaned_data.get("city") or "",
        region=form.cleaned_data.get("region") or "",
        country=form.cleaned_data.get("country") or "",
        projects=form.cleaned_data.get("projects") or "",
    )
    search.skills.set(form.cleaned_data.get("skills", []))
    # Current matches are already on screen, so only later matches count as new.
    search.seen_candidates.set(saved_search_matches(search))
    messages.success(request, 'Saved search "' + search.name + '".')
    return redirect("accounts.saved_searches")


@login_required
def saved_searches(request):
    if not is_recruiter(request.user):
        return redirect("accounts.people")
    searches = []
    for search in SavedSearch.objects.filter(recruiter=request.user).order_by("-created_at"):
        searches.append({"search": search, "new_count": new_matches(search).count()})
    return render(request, "accounts/saved_searches.html", {"searches": searches})


@login_required
def run_saved_search(request, search_id):
    search = get_object_or_404(SavedSearch, id=search_id, recruiter=request.user)
    search.seen_candidates.add(*saved_search_matches(search))
    query = {
        "city": search.city,
        "region": search.region,
        "country": search.country,
        "projects": search.projects,
        "skills": [skill.id for skill in search.skills.all()],
    }
    return redirect(reverse("accounts.candidates") + "?" + urlencode(query, doseq=True))


@login_required
@require_POST
def delete_saved_search(request, search_id):
    search = get_object_or_404(SavedSearch, id=search_id, recruiter=request.user)
    search.delete()
    return redirect("accounts.saved_searches")

    
    
@login_required
def add_project(request):
    if is_recruiter(request.user):
        return redirect("accounts.profile")

    profile = get_object_or_404(JobSeekerProfile, user=request.user)

    if request.method == "POST":
        form = ProjectForm(request.POST)
        if form.is_valid():
            project = form.save(commit=False)
            project.profile = profile
            project.save()
            return redirect("accounts.profile")
    else:
        form = ProjectForm()

    return render(request, "accounts/project_form.html", {"form": form})


@login_required
@require_POST
def delete_project(request, project_id):
    if is_recruiter(request.user):
        return redirect("accounts.profile")

    project = get_object_or_404(Project, pk=project_id, profile__user=request.user)
    project.delete()
    return redirect("accounts.profile")
