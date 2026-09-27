from django.contrib import admin
from .models import Report


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "reason",
        "submitted_by",
        "reported_user",
        "reported_job",
        "status",
        "created_at",
    )
    list_filter = ("status", "created_at")
    search_fields = (
        "reason",
        "description",
        "submitted_by__username",
        "reported_user__username",
        "reported_job__title",
    )
    readonly_fields = ("created_at",)

    def get_readonly_fields(self, request, obj=None):
        if obj:
            return (
                "submitted_by",
                "reported_user",
                "reported_job",
                "reason",
                "description",
                "created_at",
            )
        return self.readonly_fields