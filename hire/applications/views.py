from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from jobs.models import Job
from jobs.permissions import recruiter_required
from .models import Application

# Create your views here.
@login_required
def index(request):
    applications = Application.objects.filter(applicant=request.user).select_related('job')
    return render(request, 'applications/index.html', {'applications': applications})

@login_required
def apply(request, id):
    job = get_object_or_404(Job, id=id)
    if not Application.objects.filter(applicant=request.user, job=job).exists():
        Application.objects.create(
            applicant=request.user,
            job=job,
            note=request.POST.get('note', '')
        )

        cart = request.session.get('cart', [])
        if job.id in cart:
            cart.remove(job.id)
            request.session['cart'] = cart
            request.session.modified = True
    return redirect("applications.index")

@recruiter_required
def job_applications(request, job_id):
    job = get_object_or_404(Job, id=job_id, posted_by=request.user)
    applications = job.applications.select_related(
        'applicant', 'applicant__jobseekerprofile'
    )
    use_map = request.GET.get('view') == 'map'
    cities = {}
    mapped_count = 0
    if use_map:
        for application in applications:
            profile = getattr(application.applicant, 'jobseekerprofile', None)
            if profile is None or profile.latitude is None or profile.longitude is None:
                continue
            location = (profile.city.strip(), profile.region.strip(), profile.country.strip())
            if not all(location):
                continue
            key = tuple(part.casefold() for part in location)
            if key not in cities:
                cities[key] = {
                    'city': location[0],
                    'region': location[1],
                    'country': location[2],
                    'count': 0,
                    'latitude': 0,
                    'longitude': 0,
                }
            city = cities[key]
            city['count'] += 1
            city['latitude'] += profile.latitude
            city['longitude'] += profile.longitude
            mapped_count += 1

        for city in cities.values():
            city['latitude'] /= city['count']
            city['longitude'] /= city['count']
    else:
        applications = applications.prefetch_related(
            'applicant__jobseekerprofile__skills', 'applicant__jobseekerprofile__projects'
        )

    return render(request, 'applications/job_applications.html', {
        'job': job,
        'applications': applications,
        'stages': Application.Status.values,
        'use_map': use_map,
        'map_cities': list(cities.values()),
        'mapped_count': mapped_count,
        'unmapped_count': len(applications) - mapped_count if use_map else 0,
    })

@login_required
def pipeline(request, job_id):
    job = get_object_or_404(Job, id=job_id, posted_by=request.user)
    applications = job.applications.select_related('applicant')
    stages = Application.Status.values
    columns = []
    for i, stage in enumerate(stages):
        columns.append({
            'stage': stage,
            'prev': stages[i - 1] if i > 0 else None,
            'next': stages[i + 1] if i < len(stages) - 1 else None,
            'applications': [app for app in applications if app.status == stage],
        })
    return render(request, 'applications/pipeline.html', {'job': job, 'columns': columns})

@login_required
def move(request, id):
    application = get_object_or_404(Application, id=id, job__posted_by=request.user)
    status = request.POST.get('status')
    if request.method == 'POST' and status in Application.Status.values:
        application.status = status
        application.save()
    if request.POST.get('next') == 'applications':
        url = reverse('applications.job_applications', args=[application.job.id])
        return redirect(f"{url}#application-{application.id}")
    return redirect('applications.pipeline', job_id=application.job.id)
@recruiter_required
def job_applicants(request, job_id):
    job = get_object_or_404(Job, id=job_id, posted_by=request.user)
    applications = job.applications.select_related('applicant__jobseekerprofile').prefetch_related(
        'applicant__jobseekerprofile__skills',
        'applicant__jobseekerprofile__projects',
    )
    return render(request, 'applications/job_applicants.html', {'job': job, 'applications': applications})
