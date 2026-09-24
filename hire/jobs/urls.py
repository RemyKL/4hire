from django.urls import path

from . import views

app_name = 'jobs'

urlpatterns = [
    path('', views.job_list, name='list'),
    path('skills/', views.skill_search, name='skills'),
    path('skills/new/', views.skill_create, name='skill_create'),
    path('mine/', views.my_jobs, name='mine'),
    path('new/', views.job_create, name='create'),
    path('<int:job_id>/edit/', views.job_edit, name='edit'),
]
