from django.contrib import admin

from .models import Job, Skill


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = ['title', 'company', 'posted_by', 'city', 'work_arrangement', 'visa_sponsorship', 'is_active']
    list_filter = ['is_active', 'work_arrangement', 'visa_sponsorship']
    search_fields = ['title', 'company', 'city']
    filter_horizontal = ['skills']
    readonly_fields = ['created_at', 'updated_at']
    autocomplete_fields = ['posted_by']


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    search_fields = ['name']
