from django.urls import path
from . import views
urlpatterns = [
    path('', views.index, name='applications.index'),
    path('applications/apply/<int:id>/', views.apply, name='applications.apply'),
    path('pipeline/<int:job_id>/', views.pipeline, name='applications.pipeline'),
    path('job/<int:job_id>/', views.job_applications, name='applications.job_applications'),
    path('move/<int:id>/', views.move, name='applications.move'),
    path('job/<int:job_id>/', views.job_applicants, name='applications.job_applicants'),
]
