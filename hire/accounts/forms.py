from django import forms
from django.contrib.auth.forms import UserCreationForm

from .models import JobSeekerProfile


class SignUpForm(UserCreationForm):
    class Meta:
        model = UserCreationForm.Meta.model
        fields = ("username", "password1", "password2")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.help_text = ""


class JobSeekerProfileForm(forms.ModelForm):
    class Meta:
        model = JobSeekerProfile
        fields = [
            "headline",
            "skills",
            "education",
            "work_experience",
            "links",
        ]
        widgets = {
            "skills": forms.Textarea(attrs={"rows": 4}),
            "education": forms.Textarea(attrs={"rows": 4}),
            "work_experience": forms.Textarea(attrs={"rows": 6}),
            "links": forms.Textarea(attrs={"rows": 3}),
        }
        help_texts = {
            "skills": "List your skills.",
            "links": "Add additional links (LinkedIn, GitHub, etc.).",
        }
