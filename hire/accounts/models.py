from django.conf import settings
from django.core.validators import MinValueValidator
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
    address = models.CharField(max_length=255, blank=True, default="")
    city = models.CharField(max_length=100, blank=True)
    zip_code = models.CharField(
        max_length=10,
        blank=True,
        default="",
        verbose_name="ZIP code",
    )
    region = models.CharField(max_length=100, blank=True)
    country = models.CharField(max_length=100, blank=True)
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    commute_radius_miles = models.PositiveIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1)],
        verbose_name="Preferred commute radius (miles)",
        help_text="Leave blank if you do not want to filter jobs by commute distance.",
    )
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


class SavedSearch(models.Model):
    """A recruiter's saved candidate search."""
    recruiter = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='saved_searches')
    name = models.CharField(max_length=100)
    city = models.CharField(max_length=100, blank=True)
    region = models.CharField(max_length=100, blank=True)
    country = models.CharField(max_length=100, blank=True)
    projects = models.CharField(max_length=200, blank=True)
    skills = models.ManyToManyField('jobs.Skill', blank=True)
    # Candidates the recruiter has already seen; any other match counts as new.
    seen_candidates = models.ManyToManyField(settings.AUTH_USER_MODEL, blank=True, related_name='+')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return str(self.id) + ' - ' + self.name
