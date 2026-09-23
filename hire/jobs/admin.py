from django.contrib import admin

from .models import Job, Skill


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = ['title', 'company', 'city', 'work_arrangement', 'visa_sponsorship', 'is_active']
    list_filter = ['is_active', 'work_arrangement', 'visa_sponsorship']
    search_fields = ['title', 'company', 'city']
    filter_horizontal = ['skills']


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    search_fields = ['name']
