from django.urls import path

from . import views


urlpatterns = [
    path("signup/", views.signup, name="accounts.signup"),
    path("login/", views.login, name="accounts.login"),
    path("logout/", views.logout, name="accounts.logout"),
    path("profile/", views.profile, name="accounts.profile"),
    path("people/", views.people, name="accounts.people"),
    path(
        "people/<int:profile_id>/",
        views.public_profile,
        name="accounts.public_profile",
    ),
]
