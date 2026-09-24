from django.urls import path

from . import views, location_views


urlpatterns = [
    path('profile/work-location/', location_views.work_location, name='accounts.work_location'),
    path('candidates/', views.candidates, name='accounts.candidates'),
    path('candidates/location/', location_views.search_location, name='accounts.search_location'),
    path('profile/location/', location_views.profile_location, name='accounts.profile_location'),
    path("signup/", views.signup, name="accounts.signup"),
    path("login/", views.login, name="accounts.login"),
    path("logout/", views.logout, name="accounts.logout"),
    path("profile/", views.profile, name="accounts.profile"),
    path("people/", views.people, name="accounts.people"),
    path(
        "people/<int:user_id>/",
        views.public_profile,
        name="accounts.public_profile",
    ),
]
