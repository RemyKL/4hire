from django.contrib import admin

from jobs.models import Job, Skill

from .models import JobSeekerProfile, Project, RecruiterProfile, SavedSearch, UserRole


@admin.register(UserRole)
class UserRoleAdmin(admin.ModelAdmin):
    list_display = ("user", "role")
    list_filter = ("role",)
    search_fields = ("user__username",)


@admin.register(JobSeekerProfile)
class JobSeekerProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "visible_to_recruiters")
    list_filter = ("visible_to_recruiters",)
    search_fields = ("user__username",)


@admin.register(RecruiterProfile)
class RecruiterProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "company", "job_title")
    search_fields = ("user__username", "company", "job_title")

@admin.register(SavedSearch)
class SavedSearchAdmin(admin.ModelAdmin):
    list_display = ("name", "recruiter", "created_at")
    search_fields = ("name", "recruiter__username")
