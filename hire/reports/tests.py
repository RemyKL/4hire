from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from accounts.models import JobSeekerProfile, UserRole
from jobs.models import Job
from .models import Report


class ReportTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.viewer = get_user_model().objects.create_user(username="viewer")
        cls.person = get_user_model().objects.create_user(username="candidate")
        cls.profile = JobSeekerProfile.objects.create(user=cls.person)
        cls.job = Job.objects.create(
            title="Developer", company="Example", salary_minimum=10,
            salary_maximum=20,
        )

    def setUp(self):
        self.client.force_login(self.viewer)
        self.data = {"reason": "Spam", "description": "Misleading listing."}

    def test_anonymous_submission_requires_login(self):
        self.client.logout()
        for name, target in (("reports.report_job", self.job),
                             ("reports.report_user", self.person)):
            url = reverse(name, args=[target.pk])
            response = self.client.post(url, self.data)
            self.assertRedirects(
                response, f"{reverse('accounts.login')}?next={url}",
                fetch_redirect_response=False,
            )
        self.assertFalse(Report.objects.exists())

    def test_job_report_uses_authenticated_submitter_and_url_target(self):
        url = reverse("reports.report_job", args=[self.job.pk])
        self.assertContains(self.client.get(url), "Reporting: <strong>Developer</strong>")
        response = self.client.post(url, {
            **self.data, "submitted_by": self.person.pk,
            "reported_user": self.person.pk, "status": "resolved",
        })
        self.assertRedirects(response, reverse("reports.success"))
        report = Report.objects.get()
        self.assertEqual(report.submitted_by, self.viewer)
        self.assertEqual(report.reported_job, self.job)
        self.assertIsNone(report.reported_user)
        self.assertEqual(report.status, Report.Status.PENDING)

    def test_invalid_submission_does_not_create_report(self):
        response = self.client.post(
            reverse("reports.report_job", args=[self.job.pk]),
            {"reason": "", "description": ""},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Please fill in both fields.")
        self.assertFalse(Report.objects.exists())

    def test_manual_validation_rejects_blank_and_overlong_input(self):
        for name, target in (("reports.report_job", self.job),
                             ("reports.report_user", self.person)):
            url = reverse(name, args=[target.pk])
            for data, message in (
                ({"reason": "   ", "description": "Details"},
                 "Please fill in both fields."),
                ({"reason": "Spam", "description": "   "},
                 "Please fill in both fields."),
                ({"reason": "x" * 201, "description": "Details"},
                 "Keep the reason under 201 characters."),
            ):
                with self.subTest(route=name, data=data):
                    response = self.client.post(url, data)
                    self.assertContains(response, message)
                    self.assertContains(response, data["description"].strip())
                    self.assertFalse(Report.objects.exists())
            response = self.client.post(url, {
                "reason": "x" * 200, "description": "  Details  ",
            })
            self.assertRedirects(response, reverse("reports.success"))
            report = Report.objects.get()
            self.assertEqual(report.description, "Details")
            self.assertEqual(len(report.reason), 200)
            report.delete()

    def test_user_report_and_self_report_restriction(self):
        response = self.client.post(
            reverse("reports.report_user", args=[self.person.pk]), self.data,
        )
        self.assertRedirects(response, reverse("reports.success"))
        self.assertEqual(Report.objects.get().reported_user, self.person)
        response = self.client.post(
            reverse("reports.report_user", args=[self.viewer.pk]), self.data,
        )
        self.assertRedirects(response, reverse("accounts.profile"))
        self.assertEqual(Report.objects.count(), 1)

    def test_recruiter_cannot_report_hidden_candidate(self):
        UserRole.objects.create(user=self.viewer, role=UserRole.Role.RECRUITER)
        self.profile.visible_to_recruiters = False
        self.profile.save()
        response = self.client.post(
            reverse("reports.report_user", args=[self.person.pk]), self.data,
        )
        self.assertEqual(response.status_code, 404)
        self.assertFalse(Report.objects.exists())

    def test_target_validation_and_deleted_target_retention(self):
        for targets in ({}, {"reported_user": self.person, "reported_job": self.job}):
            with self.assertRaises(ValidationError):
                Report(submitted_by=self.viewer, **self.data, **targets).full_clean()
        report = Report.objects.create(
            submitted_by=self.viewer, reported_job=self.job, **self.data,
        )
        self.job.delete()
        report.refresh_from_db()
        self.assertIsNone(report.reported_job)
        report.full_clean()
