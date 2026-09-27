from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from jobs.models import Job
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