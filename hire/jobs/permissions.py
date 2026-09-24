from functools import wraps

from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from accounts.models import UserRole


def can_create_skills(user):
    return user.is_authenticated and user.is_active and (
        (user.is_staff and user.has_perm('jobs.add_skill'))
        or UserRole.objects.filter(user=user, role=UserRole.Role.RECRUITER).exists()
    )


def recruiter_required(view):
    @login_required
    @wraps(view)
    def guarded(request, *args, **kwargs):
        if not UserRole.objects.filter(user=request.user, role=UserRole.Role.RECRUITER).exists():
            return render(request, 'jobs/recruiter_required.html', status=403)
        return view(request, *args, **kwargs)
    return guarded
