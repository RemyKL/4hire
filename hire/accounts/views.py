from django.contrib.auth import login as auth_login
from django.contrib.auth import logout as auth_logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import JobSeekerProfileForm, SignUpForm
from .models import JobSeekerProfile


def signup(request):
    if request.method == "POST":
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            auth_login(request, user)
            return redirect("accounts.profile")
    elif request.method == "GET":
        form = SignUpForm()

    return render(request, "accounts/signup.html", {"form": form})


def login(request):
    if request.method == "POST":
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            auth_login(request, form.get_user())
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
    existing_profile = JobSeekerProfile.objects.filter(user=request.user).first()

    if request.method == "POST":
        form = JobSeekerProfileForm(request.POST, instance=existing_profile)
        if form.is_valid():
            saved_profile = form.save(commit=False)
            saved_profile.user = request.user
            saved_profile.save()
            return redirect("accounts.profile")
    elif request.method == "GET":
        form = JobSeekerProfileForm(instance=existing_profile)

    return render(request, "accounts/profile_form.html", {"form": form})


@login_required
def people(request):
    profiles = (
        JobSeekerProfile.objects.select_related("user")
        .exclude(user=request.user)
        .order_by("user__username", "pk")
    )
    return render(request, "accounts/people.html", {"profiles": profiles})


@login_required
def public_profile(request, profile_id):
    job_seeker_profile = get_object_or_404(
        JobSeekerProfile.objects.select_related("user"),
        pk=profile_id,
    )
    return render(
        request,
        "accounts/public_profile.html",
        {"profile": job_seeker_profile},
    )
