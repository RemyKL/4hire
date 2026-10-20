from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("messages/", include("messaging.urls")),
    path("", include("home.urls")),
    path("", include("accounts.urls")),
    path("jobs/", include("jobs.urls")),
    path("cart/", include("cart.urls")),
    path("applications/", include("applications.urls")),
    path("reports/", include("reports.urls")),
    path("recommendations/", include("recommendations.urls")),
    path("data/", include("data.urls")),

]
