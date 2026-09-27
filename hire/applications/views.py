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

@login_required
def job_applications(request, job_id):
    job = get_object_or_404(Job, id=job_id, posted_by=request.user)
    applications = job.applications.select_related(
        'applicant', 'applicant__jobseekerprofile'
    ).prefetch_related(
        'applicant__jobseekerprofile__skills', 'applicant__jobseekerprofile__projects'
    )
    return render(request, 'applications/job_applications.html', {
        'job': job,
        'applications': applications,
        'stages': Application.Status.values,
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
