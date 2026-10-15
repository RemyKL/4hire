import json
import math
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen

from django.conf import settings


class GeocodingError(Exception):
    pass


def autocomplete_location(query):
    """Return address suggestions with the location fields used by our forms."""
    if not settings.GEOAPIFY_KEY:
        raise GeocodingError("Address suggestions are unavailable right now.")

    parameters = {
        "text": query,
        "limit": 5,
        "format": "json",
        "lang": "en",
        "apiKey": settings.GEOAPIFY_KEY,
    }
    url = "https://api.geoapify.com/v1/geocode/autocomplete?" + urlencode(parameters)
    try:
        with urlopen(url, timeout=10) as response:
            payload = json.load(response)
    except (HTTPError, URLError, TimeoutError, OSError, ValueError) as error:
        raise GeocodingError("Address suggestions are unavailable right now.") from error

    if not isinstance(payload, dict) or not isinstance(payload.get("results"), list):
        raise GeocodingError("Address suggestions could not be read.")

    suggestions = []
    for result in payload["results"][:5]:
        if (
            not isinstance(result, dict)
            or result.get("result_type") not in ("building", "amenity")
            or not result.get("formatted")
            or not result.get("address_line1")
        ):
            continue
        suggestions.append({
            "label": result["formatted"],
            "address": result["address_line1"],
            "city": result.get("city") or "",
            "zip_code": result.get("postcode") or "",
            "region": result.get("state") or "",
            "country": result.get("country") or "",
        })
    return suggestions


def geocode_location(city, region, country, zip_code=None, address=None):
    """Convert a location into latitude and longitude coordinates using the Geoapify API."""

    if not zip_code or not zip_code.strip():
        raise GeocodingError("A ZIP code is required for location lookup.")

    location_parts = [
        part.strip()
        for part in (address, zip_code, city, region, country)
        if part and part.strip()
    ]

    if not settings.GEOAPIFY_KEY:
        raise GeocodingError("Location lookup is unavailable right now.")

    parameters = {
        "text": ", ".join(location_parts),
        "limit": 1,
        "format": "json",
        "apiKey": settings.GEOAPIFY_KEY,
    }
    if not address:
        parameters["type"] = "postcode"
    query = urlencode(parameters)
    url = f"https://api.geoapify.com/v1/geocode/search?{query}"

    try:
        with urlopen(url, timeout=10) as response:
            payload = json.load(response)
    except (HTTPError, URLError, TimeoutError, OSError, ValueError) as error:
        raise GeocodingError("The location could not be looked up.") from error

    results = payload.get("results", [])
    if not results or results[0].get("lat") is None or results[0].get("lon") is None:
        raise GeocodingError("The location could not be found.")

    if address and results[0].get("result_type") not in ("building", "amenity"):
        raise GeocodingError("The address could not be located. Check the full address.")

    try:
        return float(results[0]["lat"]), float(results[0]["lon"])
    except (TypeError, ValueError) as error:
        raise GeocodingError("The location could not be read.") from error


def distance_in_miles(latitude_one, longitude_one, latitude_two, longitude_two):
    """Calculate the distance between two points on the Earth using the Haversine formula."""

    earth_radius_miles = 3958.8
    latitude_one, longitude_one, latitude_two, longitude_two = map(
        math.radians,
        (latitude_one, longitude_one, latitude_two, longitude_two),
    )
    latitude_delta = latitude_two - latitude_one
    longitude_delta = longitude_two - longitude_one
    haversine = (
        math.sin(latitude_delta / 2) ** 2
        + math.cos(latitude_one)
        * math.cos(latitude_two)
        * math.sin(longitude_delta / 2) ** 2
    )
    return 2 * earth_radius_miles * math.asin(math.sqrt(haversine))


def job_is_within_radius(job, profile):
    if job.remote:
        return True

    if profile.commute_radius_miles is None:
        return True

    if not getattr(job, "zip_code", "") or not getattr(profile, "zip_code", ""):
        return False

    if any(
        coordinate is None
        for coordinate in (
            job.latitude,
            job.longitude,
            profile.latitude,
            profile.longitude,
        )
    ):
        return False

    return (
        distance_in_miles(
            profile.latitude,
            profile.longitude,
            job.latitude,
            job.longitude,
        )
        <= profile.commute_radius_miles
    )
