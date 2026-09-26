from django.contrib import admin

from .models import Conversation, EmailOutreach, Message


class MessageInline(admin.TabularInline):
    model = Message
    extra = 0
    readonly_fields = ('sender', 'body', 'created_at', 'read_at')


@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    list_display = ('recruiter', 'candidate', 'updated_at')
    search_fields = ('recruiter__username', 'candidate__username')
    inlines = [MessageInline]


@admin.register(EmailOutreach)
class EmailOutreachAdmin(admin.ModelAdmin):
    list_display = ('recruiter', 'candidate', 'subject', 'sent_at')
    search_fields = ('recruiter__username', 'candidate__username', 'subject')
    readonly_fields = ('recruiter', 'candidate', 'subject', 'body', 'sent_at')
