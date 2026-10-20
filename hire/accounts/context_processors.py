from .models import SavedSearch
from .views import new_matches


def new_match_count(request):
    """Total new candidates across the recruiter's saved searches, for the nav bar."""
    user = getattr(request, 'user', None)
    if user is None or not user.is_authenticated:
        return {}
    total = 0
    for search in SavedSearch.objects.filter(recruiter=user):
        total += new_matches(search).count()
    return {'new_match_count': total}
