from django.urls import path
from jobs.views import jobs_list

urlpatterns = [
    path('', jobs_list, name='home.index'),
    path('', jobs_list, name='jobs.list'),
]
