from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from accounts.models import JobSeekerProfile, UserRole
from jobs.models import Job
from .models import Report


@login_required(login_url="accounts.login")
def report_job(request, job_id):
    job = get_object_or_404(Job, id=job_id)

    template_data = {}
    template_data["target"] = job.title
    template_data["reason"] = ""
    template_data["description"] = ""

    if request.method == "POST":
        reason = request.POST.get("reason", "").strip()
        description = request.POST.get("description", "").strip()

        template_data["reason"] = reason
        template_data["description"] = description

        if reason == "" or description == "":
            template_data["error"] = "Please fill in both fields."
        elif len(reason) > 200:
            template_data["error"] = "Keep the reason under 201 characters."
        else:
            report = Report()
            report.reason = reason
            report.description = description
            report.submitted_by = request.user
            report.reported_job = job
            report.status = "pending"
            report.save()

            return redirect("reports.success")

    return render(request, "reports/report_form.html", {
        "template_data": template_data,
    })


@login_required(login_url="accounts.login")
def report_user(request, user_id):
    person = get_object_or_404(User, id=user_id, is_active=True)

    if person == request.user:
        return redirect("accounts.profile")

    # Respect the existing profile visibility rules.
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

    template_data = {}
    template_data["target"] = person.username
    template_data["reason"] = ""
    template_data["description"] = ""

    if request.method == "POST":
        reason = request.POST.get("reason", "").strip()
        description = request.POST.get("description", "").strip()

        template_data["reason"] = reason
        template_data["description"] = description

        if reason == "" or description == "":
            template_data["error"] = "Please fill in both fields."
        elif len(reason) > 200:
            template_data["error"] = "Keep the reason under 201 characters."
        else:
            report = Report()
            report.reason = reason
            report.description = description
            report.submitted_by = request.user
            report.reported_user = person
            report.status = "pending"
            report.save()

            return redirect("reports.success")

    return render(request, "reports/report_form.html", {
        "template_data": template_data,
    })


@login_required(login_url="accounts.login")
def report_success(request):
    return render(request, "reports/report_success.html")