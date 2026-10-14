from django.urls import include, path

from jobs import views as jobs_views

from . import views


urlpatterns = [
    path("signup/", views.signup, name="accounts.signup"),
    path("locations/autocomplete/", views.location_suggestions, name="accounts.location_suggestions"),
    path("login/", views.login, name="accounts.login"),
    path("logout/", views.logout, name="accounts.logout"),
    path("profile/", views.profile, name="accounts.profile"),
    path("profile/links/delete/", views.delete_profile_link, name="accounts.delete_profile_link"),
    path("profile/email/", views.contact_email, name="accounts.contact_email"),
    path("people/", views.people, name="accounts.people"),
    path(
        "people/<int:user_id>/",
        views.public_profile,
        name="accounts.public_profile",
    ),
    path("candidates/", views.candidates, name="accounts.candidates"),
    path("skills/search/", jobs_views.skill_search, name="skills.search"),
    path("profile/projects/add/", views.add_project, name="accounts.add_project"),
    path("profile/projects/<int:project_id>/delete/", views.delete_project, name="accounts.delete_project"),
]
