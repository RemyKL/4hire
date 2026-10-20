from django.urls import path

from . import views

app_name = "data"

urlpatterns = [
    path("", views.ExportPage, name="export"),
    path("download/", views.CSVDownload, name="download"),
]