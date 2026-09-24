"""Owner-only location preferences and session-bound recruiter search origins."""
import secrets
import time
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.cache import cache
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.debug import sensitive_post_parameters, sensitive_variables
from django.views.decorators.http import require_http_methods
from django.views.decorators.cache import never_cache
from jobs.permissions import recruiter_required
from .forms import LocationLookupForm
from .geocoding import lookup, GeocodingError
from .models import JobSeekerProfile, RecruiterProfile, UserRole
from django import forms
from django.http import QueryDict, HttpResponseRedirect
from django.urls import reverse


def discard_pending(request, purpose):
    token = request.session.pop('location_pending_' + purpose, None)
    if token:
        cache.delete('location-choice:' + token)


def throttle(user_id):
    key = f'geocoding-rate:{user_id}:{int(time.time()) // 60}'
    cache.add(key, 0, timeout=65)
    try:
        return cache.incr(key) <= 10
    except ValueError:
        return False


def lookup_form(purpose, data=None, initial=None):
    form = LocationLookupForm(data, initial=initial)
    if purpose == 'work':
        form.fields['mode'].choices = [('address', 'Address')]
        form.fields['mode'].initial = 'address'
        form.fields['mode'].widget = forms.HiddenInput()
    return form


def search_filters(data):
    # Carry only search fields; never a redirect URL or stale center token.
    query = QueryDict(mutable=True)
    for name in ('skills', 'location', 'projects', 'radius'):
        if name in data:
            query.setlist(name, data.getlist(name))
    return query.urlencode()


def return_to_search(query):
    return HttpResponseRedirect(reverse('accounts.candidates') + ('?' + query if query else ''))


@sensitive_variables()
def location_flow(request, purpose, profile=None):
    form = lookup_form(purpose, request.POST if request.POST.get('action') == 'lookup' else None)
    if purpose == 'search' and request.method == 'GET':
        request.session['candidate_search_filters'] = search_filters(request.GET)
    choices = []
    error = ''
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'lookup':
            discard_pending(request, purpose)
        if action == 'use_work' and purpose == 'search':
            request.session.pop('candidate_search_origin', None)
            discard_pending(request, purpose)
            return return_to_search(search_filters(request.POST))
        if action == 'clear' and purpose == 'work':
            profile.work_location = None
            profile.save(update_fields=['work_location'])
            request.session.pop('candidate_search_origin', None)
            discard_pending(request, purpose)
            messages.success(request, 'Work location removed.')
            return redirect('accounts.profile')
        if action == 'clear' and profile is not None:
            profile.location_choice_made = True
            profile.location_mode = 'none'
            profile.private_address = profile.city = profile.region = profile.country = ''
            profile.latitude = profile.longitude = profile.location_bounds = None
            profile.save(update_fields=['location_choice_made', 'location_mode', 'private_address', 'city', 'region', 'country', 'latitude', 'longitude', 'location_bounds'])
            discard_pending(request, purpose)
            messages.success(request, 'Location removed. You will still appear in searches without location filters.')
            return redirect('accounts.profile')
        if action == 'confirm':
            token = request.session.get('location_pending_' + purpose)
            pending = cache.get('location-choice:' + token) if token else None
            if not pending or pending['user'] != request.user.pk or pending['purpose'] != purpose:
                error = 'This lookup expired. Please look up the location again.'
            else:
                selected = next((c for c in pending['choices'] if c['id'] == request.POST.get('choice')), None)
                if selected is None:
                    error = 'Select one of the matched locations to confirm.'
                    choices = pending['choices']
                    form = lookup_form(purpose, initial=pending['input'])
                else:
                    if purpose == 'work':
                        profile.work_location = {
                            'id': secrets.token_urlsafe(18), 'lat': selected['lat'], 'lon': selected['lon'],
                            'formatted': selected['formatted'], 'mode': 'address',
                        }
                        profile.save(update_fields=['work_location'])
                        request.session.pop('candidate_search_origin', None)
                        target = 'accounts.profile'
                        messages.success(request, 'Work location saved as your default candidate search center.')
                    elif profile is not None:
                        profile.location_choice_made = True
                        profile.location_mode = pending['mode']
                        profile.private_address = selected['formatted'] if pending['mode'] == 'address' else ''
                        profile.city, profile.region, profile.country = selected['city'], selected['region'], selected['country']
                        profile.latitude, profile.longitude = selected['lat'], selected['lon']
                        profile.location_bounds = selected['bounds'] if pending['mode'] == 'city' else None
                        profile.save(update_fields=['location_choice_made', 'location_mode', 'private_address', 'city', 'region', 'country', 'latitude', 'longitude', 'location_bounds'])
                        target = 'accounts.profile'
                        messages.success(request, 'Location saved. Recruiters can see your city, but not your address or coordinates.')
                    else:
                        request.session['candidate_search_origin'] = {
                            'id': secrets.token_urlsafe(18), 'lat': selected['lat'], 'lon': selected['lon'],
                            'formatted': selected['formatted'], 'mode': pending['mode'],
                        }
                        target = 'accounts.candidates'
                        messages.success(request, 'Search location updated.')
                    discard_pending(request, purpose)
                    if purpose == 'search':
                        return return_to_search(request.session.pop('candidate_search_filters', ''))
                    return redirect(target)
        elif action == 'lookup' and form.is_valid():
            if not throttle(request.user.pk):
                error = 'Too many lookups. Please wait one minute before trying again.'
            else:
                try:
                    choices = lookup(form.cleaned_data['query'], form.cleaned_data['mode'])
                    for choice in choices:
                        choice['id'] = secrets.token_urlsafe(16)
                    token = secrets.token_urlsafe(24)
                    cache.set('location-choice:' + token, {
                        'user': request.user.pk, 'purpose': purpose, 'mode': form.cleaned_data['mode'],
                        'choices': choices, 'input': form.cleaned_data,
                    }, timeout=600)
                    request.session['location_pending_' + purpose] = token
                except GeocodingError as exc:
                    error = str(exc)
    return render(request, 'accounts/location_form.html', {
        'form': form, 'choices': choices, 'error': error, 'is_search_center': purpose == 'search',
        'profile': profile, 'is_work_location': purpose == 'work',
        'return_query': request.session.get('candidate_search_filters', '') if purpose == 'search' else '',
    })


@login_required
@never_cache
@sensitive_post_parameters('query')
@require_http_methods(['GET', 'POST'])
def profile_location(request):
    if UserRole.objects.filter(user=request.user, role='recruiter').exists():
        return render(request, 'accounts/seeker_required.html', status=403)
    profile = get_object_or_404(JobSeekerProfile, user=request.user)
    return location_flow(request, 'profile', profile)


@recruiter_required
@never_cache
@sensitive_post_parameters('query')
@require_http_methods(['GET', 'POST'])
def search_location(request):
    return location_flow(request, 'search')


@recruiter_required
@never_cache
@sensitive_post_parameters('query')
@require_http_methods(['GET', 'POST'])
def work_location(request):
    profile = get_object_or_404(RecruiterProfile, user=request.user)
    return location_flow(request, 'work', profile)
