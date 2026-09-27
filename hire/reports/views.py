from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods

from accounts.models import JobSeekerProfile, UserRole
from jobs.models import Job
from .forms import ReportForm
from .models import Report


@login_required(login_url="accounts.login")
@require_http_methods(["GET", "POST"])
def report_job(request, job_id):
    job = get_object_or_404(Job, pk=job_id)

    report = Report(
        submitted_by=request.user,
        reported_job=job,
    )

    form = ReportForm(
        request.POST if request.method == "POST" else None,
        instance=report,
    )

    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("reports.success")

    return render(request, "reports/report_form.html", {
        "form": form,
        "target_label": f"{job.title} at {job.company}",
    })


@login_required(login_url="accounts.login")
@require_http_methods(["GET", "POST"])
def report_user(request, user_id):
    person = get_object_or_404(
        get_user_model(),
        pk=user_id,
        is_active=True,
    )

    if person == request.user:
        return HttpResponseForbidden(
            "You cannot report your own account."
        )

    # Follow the same visibility rules as the profile page.
    person_is_recruiter = UserRole.objects.filter(
        user=person,
        role=UserRole.Role.RECRUITER,
    ).exists()

    if not person_is_recruiter:
        profiles = JobSeekerProfile.objects.filter(user=person)

        viewer_is_recruiter = UserRole.objects.filter(
            user=request.user,
            role=UserRole.Role.RECRUITER,
        ).exists()

        if viewer_is_recruiter:
            profiles = profiles.filter(visible_to_recruiters=True)

        get_object_or_404(profiles)

    report = Report(
        submitted_by=request.user,
        reported_user=person,
    )

    form = ReportForm(
        request.POST if request.method == "POST" else None,
        instance=report,
    )

    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("reports.success")

    return render(request, "reports/report_form.html", {
        "form": form,
        "target_label": person.username,
    })


@login_required(login_url="accounts.login")
def report_success(request):
    return render(request, "reports/report_success.html")