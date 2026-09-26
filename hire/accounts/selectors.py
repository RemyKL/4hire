"""Candidate queries shared by recruiter-facing views."""
import re

from django.db.models import Q

from .models import JobSeekerProfile, UserRole


def candidate_queryset(filters):
    qs = JobSeekerProfile.objects.filter(visible_to_recruiters=True, user__is_active=True).exclude(
        user__account_role__role=UserRole.Role.RECRUITER
    ).select_related('user').prefetch_related('skills', 'projects').order_by('user__username', 'pk')
    for skill in filters.get('skills', []):
        qs = qs.filter(skills=skill)
    if filters.get('location'):
        text = re.escape(filters['location'])
        qs = qs.filter(Q(city__iregex=text) | Q(region__iregex=text) | Q(country__iregex=text))
    if filters.get('projects'):
        text = re.escape(filters['projects'])
        qs = qs.filter(Q(projects__name__iregex=text) | Q(projects__description__iregex=text))
    return qs.distinct()
