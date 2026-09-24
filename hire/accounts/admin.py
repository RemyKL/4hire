from django.contrib import admin

from .models import JobSeekerProfile, RecruiterProfile, UserRole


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
    filter_horizontal = ("skills",)
    # Location changes must go through the verified owner flow.
    readonly_fields = ('location_mode', 'city', 'region', 'country')


@admin.register(RecruiterProfile)
class RecruiterProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "company", "job_title")
    search_fields = ("user__username", "company", "job_title")
