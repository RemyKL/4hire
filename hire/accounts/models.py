from django.conf import settings
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator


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
    class LocationMode(models.TextChoices):
        NONE = 'none', 'Do not use my location'
        CITY = 'city', 'Use only my city'
        ADDRESS = 'address', 'Use my address for distance matching'

    location_choice_made = models.BooleanField(default=False, editable=False)
    location_mode = models.CharField(max_length=10, choices=LocationMode.choices, default='none')
    city = models.CharField(max_length=120, blank=True)
    region = models.CharField(max_length=120, blank=True)
    country = models.CharField(max_length=120, blank=True)
    private_address = models.CharField(max_length=500, blank=True, editable=False)
    latitude = models.FloatField(null=True, blank=True, editable=False,
        validators=[MinValueValidator(-90), MaxValueValidator(90)])
    longitude = models.FloatField(null=True, blank=True, editable=False,
        validators=[MinValueValidator(-180), MaxValueValidator(180)])
    location_bounds = models.JSONField(null=True, blank=True, editable=False)

    @property
    def public_location(self):
        if self.location_mode == 'none':
            return ''
        return ', '.join(part for part in [self.city, self.region, self.country] if part)

    headline = models.CharField(max_length=200)
    skills = models.ManyToManyField('jobs.Skill', blank=True, related_name='profiles')
    education = models.TextField()
    work_experience = models.TextField()
    links = models.TextField(blank=True)
    visible_to_recruiters = models.BooleanField(
        default=True,
        verbose_name="Allow recruiters to view my profile",
        help_text="Uncheck this option to hide your profile from recruiters.",
    )

    def __str__(self):
        return f"{self.user.username}'s profile"


class RecruiterProfile(models.Model):
    # Server-verified private search default; never accepted by the profile form.
    work_location = models.JSONField(null=True, blank=True, editable=False)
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
    title = models.CharField(max_length=200)
    description = models.TextField(max_length=5000)
    url = models.URLField(blank=True)

    class Meta:
        ordering = ['pk']

    def __str__(self):
        return self.title
