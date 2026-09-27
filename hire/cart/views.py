from django.shortcuts import render
from django.shortcuts import get_object_or_404, redirect
from jobs.models import Job
from applications.models import Application

# Create your views here.
def index(request):
    jobsInCart = []
    cart = request.session.get('cart', [])
    
    
    if (cart != []):
        jobsInCart = Job.objects.filter(id__in=cart)

    # cartData = {}
    # cartData['jobsInCart'] = jobsInCart

    applied_job_ids = []
    if request.user.is_authenticated:
        applied_job_ids = Application.objects.filter(
            applicant=request.user
        ).values_list('job_id', flat=True)

    return render(request, 'cart/index.html', {'jobs': jobsInCart, 'applied_jobs': applied_job_ids});

def add(request, id):
    get_object_or_404(Job, id=id)
    cart = request.session.get('cart', [])

    if id not in cart:
        cart.append(id)

    request.session['cart'] = cart
    return redirect('cart.index')

def remove(request, id):
    get_object_or_404(Job, id=id)
    cart = request.session.get('cart', [])

    if id in cart:
        cart.remove(id)

    request.session['cart'] = cart
    return redirect('cart.index')
    