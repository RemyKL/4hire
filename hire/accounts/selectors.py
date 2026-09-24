"""Candidate queries and straight-line distance calculations for small datasets."""
import math
import re
from django.db.models import Q
from .models import JobSeekerProfile, UserRole

EARTH_MILES = 3958.7613


def distance_miles(lat1, lon1, lat2, lon2):
    a, b = math.radians(lat1), math.radians(lat2)
    dlat, dlon = b-a, math.radians(lon2-lon1)
    h = math.sin(dlat/2)**2 + math.cos(a)*math.cos(b)*math.sin(dlon/2)**2
    return EARTH_MILES * 2 * math.asin(math.sqrt(max(0, min(1, h))))


def distance_to_bounds(lat, lon, bounds):
    """Minimum great-circle distance to a lat/lon rectangle, including dateline wrap."""
    west, south, east, north = bounds
    inside_lon = west <= lon <= east if west <= east else lon >= west or lon <= east
    nearest_lon = lon if inside_lon else min([west, east], key=lambda x: abs((x-lon+180)%360-180))
    delta = math.radians((nearest_lon-lon+180)%360-180)
    center = math.radians(lat)
    optimal = math.degrees(math.atan2(math.sin(center), math.cos(center)*math.cos(delta)))
    options = [south, north, min(north, max(south, optimal))]
    return min(distance_miles(lat, lon, x, nearest_lon) for x in options)


def candidate_queryset(filters):
    qs = JobSeekerProfile.objects.filter(visible_to_recruiters=True, user__is_active=True).exclude(
        user__account_role__role=UserRole.Role.RECRUITER
    ).select_related('user').prefetch_related('skills', 'projects').order_by('user__username', 'pk')
    for skill in filters.get('skills', []):
        qs = qs.filter(skills=skill)
    if filters.get('location'):
        text = re.escape(filters['location'])
        qs = qs.exclude(location_mode='none').filter(
            Q(city__iregex=text) | Q(region__iregex=text) | Q(country__iregex=text))
    if filters.get('projects'):
        text = re.escape(filters['projects'])
        qs = qs.filter(Q(projects__title__iregex=text) | Q(projects__description__iregex=text))
    return qs.distinct()


def radius_candidates(qs, origin, radius):
    exact, possible = [], []
    for profile in qs.exclude(location_mode='none').exclude(latitude=None).exclude(longitude=None):
        distance = distance_miles(origin['lat'], origin['lon'], profile.latitude, profile.longitude)
        if profile.location_mode == 'address' and distance <= radius:
            exact.append(profile)
        elif profile.location_mode == 'city':
            approximate = (distance_to_bounds(origin['lat'], origin['lon'], profile.location_bounds)
                           if profile.location_bounds else distance)
            if approximate <= radius:
                possible.append(profile)
    # Alphabetic ordering, no exact distances or coordinates exposed in HTML.
    return exact, possible
