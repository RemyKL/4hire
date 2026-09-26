from django.db.models import Q

from .models import Message


def unread_count(user):
    return Message.objects.filter(read_at=None).exclude(sender=user).filter(
        Q(conversation__recruiter=user) | Q(conversation__candidate=user)).count()
