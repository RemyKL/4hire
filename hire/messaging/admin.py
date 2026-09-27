from django.contrib import admin

from .models import Conversation, EmailOutreach, Message

admin.site.register(Conversation)
admin.site.register(Message)
admin.site.register(EmailOutreach)
