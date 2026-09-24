"""Small server-side Geoapify adapter. Never log request URLs or raw responses."""
import json
import math
import ssl
import certifi
from http.client import HTTPException
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from django.conf import settings
from django.views.decorators.debug import sensitive_variables


class GeocodingError(Exception):
    pass


def valid_point(lat, lon):
    return (isinstance(lat, (int, float)) and isinstance(lon, (int, float))
            and math.isfinite(lat) and math.isfinite(lon)
            and -90 <= lat <= 90 and -180 <= lon <= 180)


def valid_bounds(bounds):
    return (isinstance(bounds, list) and len(bounds) == 4
            and valid_point(bounds[1], bounds[0]) and valid_point(bounds[3], bounds[2])
            and bounds[1] <= bounds[3])


@sensitive_variables()
def lookup(text, mode):
    if not settings.GEOAPIFY_API_KEY:
        raise GeocodingError('Location lookup is not configured yet. Ask the project administrator to set GEOAPIFY_API_KEY.')
    params = {'text': text, 'limit': 5, 'lang': 'en', 'apiKey': settings.GEOAPIFY_API_KEY}
    if mode == 'city':
        params['type'] = 'city'
    request = Request('https://api.geoapify.com/v1/geocode/search?' + urlencode(params),
                      headers={'User-Agent': '4hire/US12', 'Accept': 'application/json'})
    try:
        with urlopen(request, timeout=8, context=ssl.create_default_context(cafile=certifi.where())) as response:
            data = json.loads(response.read(1_000_000))
    except (URLError, TimeoutError, OSError, ValueError, HTTPException):
        raise GeocodingError('Location lookup is temporarily unavailable. Please try again; your saved location has not changed.') from None
    if not isinstance(data, dict) or not isinstance(data.get('features'), list):
        raise GeocodingError('Location lookup returned an invalid response. Please try again.')
    choices = []
    for feature in data['features'][:5]:
        if not isinstance(feature, dict):
            continue
        p = feature.get('properties')
        if not isinstance(p, dict):
            continue
        rank = p.get('rank') or {}
        if not isinstance(rank, dict) or not valid_point(p.get('lat'), p.get('lon')):
            continue
        # full_match describes address LEVEL only; confidence is also required.
        if rank.get('confidence') != 1:
            continue
        if mode == 'address':
            building = p.get('result_type') == 'building' and rank.get('match_type') == 'full_match'
            # Places within a building can carry a complete address too. Require
            # explicit component confidence, never merely a named-place match.
            amenity = (p.get('result_type') == 'amenity'
                       and rank.get('match_type') in ('full_match', 'inner_part')
                       and all(rank.get(key) == 1 for key in (
                           'confidence_city_level', 'confidence_street_level', 'confidence_building_level')))
            if not ((building or amenity) and p.get('housenumber') and p.get('street')
                    and rank.get('confidence_building_level', 1) == 1
                    and rank.get('confidence_street_level', 1) == 1):
                continue
        if mode == 'city' and p.get('result_type') != 'city':
            continue
        city = p.get('city') or p.get('town') or p.get('village') or ''
        if not all(isinstance(value, str) and value for value in (city, p.get('country'), p.get('formatted'))):
            continue
        if not isinstance(p.get('state', ''), str):
            continue
        if any(len(str(p.get(key, ''))) > limit for key, limit in
               [('formatted', 500), ('country', 120), ('state', 120)] ) or len(city) > 120:
            continue
        choices.append({'formatted': p['formatted'], 'city': city,
                        'region': p.get('state', ''), 'country': p['country'],
                        'lat': p['lat'], 'lon': p['lon'],
                        'bounds': feature.get('bbox') if mode == 'city' and valid_bounds(feature.get('bbox')) else None})
    if not choices:
        label = 'complete address' if mode == 'address' else 'city'
        raise GeocodingError(f'We could not confidently match that {label}. Nothing was saved. Check the spelling, include the country, and try again. Address matching requires a house number and street; city-only results cannot be used as an address.')
    return choices
