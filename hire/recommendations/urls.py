from django.urls import path
from . import views
urlpatterns = [
    path('', views.recJobs, name='recommendations.recJobs'),
    path('', views.recCands, name='recommendations.recCands'),

]