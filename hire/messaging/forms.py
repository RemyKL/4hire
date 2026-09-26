from django import forms

from .models import EmailOutreach, Message


class MessageForm(forms.ModelForm):
    class Meta:
        model = Message
        fields = ['body']
        labels = {'body': 'Message'}
        widgets = {'body': forms.Textarea(attrs={'rows': 5, 'maxlength': 5000})}
        # The form field strips whitespace, so blank messages fail as "required".
        error_messages = {'body': {'required': 'Write a message before sending.'}}


class EmailOutreachForm(forms.ModelForm):
    class Meta:
        model = EmailOutreach
        fields = ['subject', 'body']
        labels = {'body': 'Message'}
        widgets = {
            'subject': forms.TextInput(attrs={'maxlength': 150}),
            'body': forms.Textarea(attrs={'rows': 8, 'maxlength': 5000}),
        }
        error_messages = {
            'subject': {'required': 'Add a subject line.'},
            'body': {'required': 'Write a message before sending.'},
        }
