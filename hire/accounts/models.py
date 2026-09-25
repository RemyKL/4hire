from django.conf import settings
from django.db import models


class UserRole(models.Model):
    class Role(models.TextChoices):
        JOB_SEEKER = "job_seeker", "Job Seeker"
        RECRUITER = "recruiter", "Recruiter"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="account_role",
    )
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.JOB_SEEKER,
    )

    def __str__(self):
        return f"{self.user.username} - {self.get_role_display()}"


class JobSeekerProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    headline = models.CharField(max_length=200)
    skills = models.ManyToManyField('jobs.Skill', related_name='candidate_profiles', blank=True)
    education = models.TextField()
    work_experience = models.TextField()
    links = models.TextField(blank=True)
    city = models.CharField(max_length=100, blank=True)
    region = models.CharField(max_length=100, blank=True)
    country = models.CharField(max_length=100, blank=True)
    visible_to_recruiters = models.BooleanField(
        default=True,
        verbose_name="Allow recruiters to view my profile",
        help_text="Uncheck this option to hide your profile from recruiters.",
    )

    def __str__(self):
        return f"{self.user.username}'s profile"


class RecruiterProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="recruiter_profile",
    )
    company = models.CharField(max_length=200)
    job_title = models.CharField(max_length=200)
    company_website = models.URLField(blank=True)
    about = models.TextField(blank=True)

    def __str__(self):
        return f"{self.user.username}'s recruiter profile"

class Project(models.Model):
    profile = models.ForeignKey(JobSeekerProfile, on_delete=models.CASCADE, related_name='projects')
    name = models.CharField(max_length=200)
    description = models.TextField()
    link = models.URLField(blank=True)

    def __str__(self):
        return self.name
