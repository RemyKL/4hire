from django.conf import settings
from django.db import models


class Conversation(models.Model):
    """A private thread between one recruiter and one candidate."""
    recruiter = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                  related_name='recruiter_conversations')
    candidate = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                  related_name='candidate_conversations')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at', '-pk']
        constraints = [
            models.UniqueConstraint(fields=['recruiter', 'candidate'], name='unique_conversation_pair'),
        ]

    def other_participant(self, user):
        return self.candidate if user.pk == self.recruiter_id else self.recruiter

    def has_participant(self, user):
        return user.pk in (self.recruiter_id, self.candidate_id)

    def __str__(self):
        return f'{self.recruiter} ↔ {self.candidate}'


class Message(models.Model):
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                               related_name='sent_messages')
    body = models.TextField(max_length=5000)
    created_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['created_at', 'pk']

    def __str__(self):
        return f'{self.sender}: {self.body[:40]}'


class EmailOutreach(models.Model):
    """Record of an email a recruiter sent to a candidate's private address via 4hire."""
    recruiter = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                  related_name='sent_outreach_emails')
    candidate = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                  related_name='received_outreach_emails')
    subject = models.CharField(max_length=150)
    body = models.TextField(max_length=5000)
    sent_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-sent_at', '-pk']
        verbose_name_plural = 'email outreach'

    def __str__(self):
        return f'{self.recruiter} → {self.candidate}: {self.subject}'
