from django.urls import path
from . import views
urlpatterns = [
    path('', views.jobs_list, name='jobs.list'),
    path("skills/search/", views.skill_search, name="skills.search")
]