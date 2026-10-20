import csv

from django.contrib.auth import get_user_model
from django.http import HttpResponse, HttpResponseForbidden, HttpResponseBadRequest
from django.shortcuts import render

from applications.models import Application
from jobs.models import Job
from reports.models import Report

def isAdmin(request):
    return request.user.is_authenticated and request.user.is_staff

def ExportPage(request):
    if not isAdmin(request):
        return HttpResponseForbidden("You do not have permission to access this page.")
    return render(request, "data/export.html")

def CSVDownload(request):
    if not isAdmin(request):
            return HttpResponseForbidden("You do not have permission to access this page.")
    section = request.GET.get("dataset")
    if section not in ("jobs", "applications", "users", "reports"):
        return HttpResponseBadRequest("Invalid dataset.")
    if section == "jobs":
         jobdata = Job.objects.all()
         response = HttpResponse(content_type="text/csv")
         response["Content-Disposition"] = 'attachment; filename="jobs.csv"'
         writer = csv.writer(response)
         writer.writerow([
            "Job ID", "Job Title", "Company", "Description",
            "City", "ZIP Code", "Region", "Country",
            "Salary Minimum", "Salary Maximum",
            "Remote", "Visa Sponsorship", "Skills", "Recruiter ID"
        ])
         jobs = Job.objects.prefetch_related("skills").order_by("id")
         for job in jobs:
            skills = ", ".join(skill.name for skill in job.skills.all())
            writer.writerow([
                job.id,
                job.title,
                job.company,
                job.description,
                job.city,
                job.zip_code,
                job.region,
                job.country,
                job.salary_minimum,
                job.salary_maximum,
                "Yes" if job.remote else "No",
                "Yes" if job.visa_sponsorship else "No",
                skills,
                job.posted_by_id,
            ])
    elif section == "applications":
        writer.writerow([
            "Application ID",
            "Applicant ID",
            "Job ID",
            "Job Title",
            "Company",
            "Status",
            "Applied At",
            "Updated At",
        ])
        applications = Application.objects.select_related("job").order_by("id")
        for application in applications:
            writer.writerow([
                application.id,
                application.applicant_id,
                application.job.id,
                application.job.title,
                application.job.company,
                application.status,
                application.applied_at,
                application.updated_at,
            ])
    elif section == "users":
        writer.writerow([
            "User ID",
            "Role",
            "Date Joined",
            "Active",
            "Staff",
        ])
        User = get_user_model()
        users = User.objects.select_related("account_role").order_by("id")

        for user in users:
            account_role = getattr(user, "account_role", None)
            writer.writerow([
                user.id,
                account_role.get_role_display() if account_role else "",
                user.date_joined.isoformat(),
                "Yes" if user.is_staff else "No",
            ])
    elif section == "reports":
        writer.writerow([
            "Report ID",
            "Submitted By ID",
            "Reported User ID",
            "Reported Job ID",
            "Reason",
            "Status",
            "Created At",
        ])
        reports = Report.objects.order_by("id")
        for report in reports:
            writer.writerow([
                report.id,
                report.submitted_by_id,
                report.reported_user_id,
                report.reported_job_id,
                report.reason,
                report.status,
                report.created_at.isoformat(),
            ])
    return response

