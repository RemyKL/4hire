from django.urls import path
from . import views
urlpatterns = [
    path('jobs/', views.recJobs, name='recommendations.recJobs'),
    path('candidates/', views.recCands, name='recommendations.recCands'),

]