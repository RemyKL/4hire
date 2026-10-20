from django.urls import path
from django.views.generic import RedirectView
from . import views
urlpatterns = [
    path('', RedirectView.as_view(pattern_name='home.index', query_string=True)),
    path('my-jobs/', views.my_jobs, name='jobs.my_jobs'),
    path('my-jobs/<int:job_id>/edit/', views.edit_job, name='jobs.edit_job'),
    path('post-job/', views.post_job, name='jobs.post_job'),
    path("skills/search/", views.skill_search, name="skills.search"),
    path('skills/create/', views.create_skill, name='skills.create'),
    path('my-jobs/<int:job_id>/delete/', views.delete_job, name='jobs.delete_job'),
]
