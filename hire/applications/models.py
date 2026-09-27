from django.db import models
from django.conf import settings

class Application(models.Model):
    class Status(models.TextChoices):
        APPLIED = "Applied", "applied"
        REVIEW = "Review", 'review'
        INTERVIEW = "Interview", 'interview'
        OFFER = "Offer", 'offer'
        CLOSED = "Closed", 'closed'

    applicant = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='applications')
    job = models.ForeignKey('jobs.Job', on_delete=models.CASCADE, related_name='applications')
    note = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.APPLIED)
    applied_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('applicant', 'job')
        ordering = ['-applied_at']

    def __str__(self):
        return f"{self.applicant} → {self.job} ({self.status})"