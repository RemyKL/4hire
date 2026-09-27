from django import forms

from .models import EmailOutreach, Message


class MessageForm(forms.ModelForm):
    class Meta:
        model = Message
        fields = ['body']
        labels = {'body': 'Message'}
        widgets = {'body': forms.Textarea(attrs={'rows': 5})}


class EmailOutreachForm(forms.ModelForm):
    class Meta:
        model = EmailOutreach
        fields = ['subject', 'body']
        labels = {'body': 'Message'}
        widgets = {'body': forms.Textarea(attrs={'rows': 8})}
