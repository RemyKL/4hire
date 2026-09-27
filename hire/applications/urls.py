from django.urls import path
from . import views
urlpatterns = [
    path('', views.index, name='applications.index'),
    path('applications/apply/<int:id>/', views.apply, name='applications.apply'),
    path('job/<int:job_id>/', views.job_applicants, name='applications.job_applicants'),
]
