from django.db import models
from django.contrib.auth.models import User


class Conversation(models.Model):
    """A private thread between one recruiter and one candidate."""
    recruiter = models.ForeignKey(User, on_delete=models.CASCADE, related_name='recruiter_conversations')
    candidate = models.ForeignKey(User, on_delete=models.CASCADE, related_name='candidate_conversations')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def other_participant(self, user):
        if user == self.recruiter:
            return self.candidate
        return self.recruiter

    def __str__(self):
        return str(self.id) + ' - ' + self.recruiter.username + ' / ' + self.candidate.username


class Message(models.Model):
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_messages')
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    read = models.BooleanField(default=False)

    def __str__(self):
        return str(self.id) + ' - ' + self.sender.username


class EmailOutreach(models.Model):
    """Record of an email a recruiter sent to a candidate through 4hire."""
    recruiter = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_outreach_emails')
    candidate = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_outreach_emails')
    subject = models.CharField(max_length=150)
    body = models.TextField()
    sent_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return str(self.id) + ' - ' + self.subject
