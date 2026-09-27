from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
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
def job_applicants(request, job_id):
    job = get_object_or_404(Job, id=job_id, posted_by=request.user)
    applications = job.applications.select_related('applicant__jobseekerprofile').prefetch_related(
        'applicant__jobseekerprofile__skills',
        'applicant__jobseekerprofile__projects',
    )
    return render(request, 'applications/job_applicants.html', {'job': job, 'applications': applications})
