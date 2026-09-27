from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from accounts.models import JobSeekerProfile, UserRole
from jobs.models import Job
from .models import Application


class RecruiterApplicationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.recruiter = User.objects.create_user(username="recruiter")
        UserRole.objects.create(user=cls.recruiter, role=UserRole.Role.RECRUITER)
        cls.other_recruiter = User.objects.create_user(username="other")
        UserRole.objects.create(user=cls.other_recruiter, role=UserRole.Role.RECRUITER)
        cls.candidate = User.objects.create_user(username="candidate")
        UserRole.objects.create(user=cls.candidate, role=UserRole.Role.JOB_SEEKER)
        JobSeekerProfile.objects.create(
            user=cls.candidate, headline="Backend developer",
            education="Georgia Tech", work_experience="Intern at Example",
            visible_to_recruiters=False,
        )
        cls.job = Job.objects.create(
            title="Developer", company="Example", salary_minimum=10,
            salary_maximum=20, posted_by=cls.recruiter,
        )
        cls.application = Application.objects.create(
            applicant=cls.candidate, job=cls.job, note="Excited to apply!",
        )

    def url(self):
        return reverse("applications.job_applicants", args=[self.job.id])

    def test_applicants_page_shows_profile_and_application(self):
        self.client.force_login(self.recruiter)
        response = self.client.get(self.url())
        self.assertContains(response, "candidate")
        self.assertContains(response, "Backend developer")
        self.assertContains(response, "Georgia Tech")
        self.assertContains(response, "Intern at Example")
        self.assertContains(response, "Excited to apply!")

    def test_other_recruiter_cannot_view(self):
        self.client.force_login(self.other_recruiter)
        self.assertEqual(self.client.get(self.url()).status_code, 404)

    def test_job_seeker_cannot_view(self):
        self.client.force_login(self.candidate)
        self.assertEqual(self.client.get(self.url()).status_code, 403)

    def test_cart_apply_then_recruiter_sees_note(self):
        seeker = get_user_model().objects.create_user(username="seeker")
        self.client.force_login(seeker)
        self.client.post(reverse("cart.add", args=[self.job.id]))
        self.client.post(reverse("applications.apply", args=[self.job.id]), {"note": "From my cart"})

        self.client.force_login(self.recruiter)
        response = self.client.get(self.url())
        self.assertContains(response, "From my cart")
        self.assertContains(response, "has not filled out a profile yet")
