from django.conf import settings
from django.db import models


class JobSeekerProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    headline = models.CharField(max_length=200)
    skills = models.TextField()
    education = models.TextField()
    work_experience = models.TextField()
    links = models.TextField(blank=True)

    def __str__(self):
        return f"{self.user.username}'s profile"
