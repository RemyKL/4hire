from django.contrib.auth import get_user_model
from django.contrib.auth import login as auth_login
from django.contrib.auth import logout as auth_logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.db.models import Q
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import JobSeekerProfileForm, RecruiterProfileForm, SignUpForm
from .models import JobSeekerProfile, RecruiterProfile, UserRole

User = get_user_model()


def is_recruiter(user):
    account_role = UserRole.objects.filter(user=user).first()
    return account_role is not None and account_role.role == UserRole.Role.RECRUITER


def signup(request):
    if request.method == "POST":
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            role = form.cleaned_data["role"]
            UserRole.objects.create(user=user, role=role)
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

    if request.method == "POST":
        form = form_class(request.POST, instance=existing_profile)
        if form.is_valid():
            with transaction.atomic():
                saved_profile = form.save(commit=False)
                saved_profile.user = request.user
                saved_profile.save()
                form.save_m2m()
            return redirect("accounts.profile")
    else:
        form = form_class(instance=existing_profile)

    selected_skills = []
    if not recruiter_view:
        selected_skills = (form.cleaned_data.get('skills', []) if form.is_bound
                           else existing_profile.skills.all() if existing_profile else [])
    return render(request, template_name, {
        "form": form, "selected_skills": selected_skills,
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
