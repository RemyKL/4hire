from django.urls import path
from . import views

urlpatterns = [
    path(
        "job/<int:job_id>/",
        views.report_job,
        name="reports.report_job",
    ),
    path(
        "user/<int:user_id>/",
        views.report_user,
        name="reports.report_user",
    ),
    path(
        "success/",
        views.report_success,
        name="reports.success",
    ),
]