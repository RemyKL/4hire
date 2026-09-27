from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from jobs.models import Skill

from .models import JobSeekerProfile, Project, RecruiterProfile, UserRole


class SignUpForm(UserCreationForm):
    role = forms.ChoiceField(
        label="Account type",
        choices=UserRole.Role.choices,
        widget=forms.RadioSelect,
    )
    headline = forms.CharField(
        max_length=200, required=False,
        label="Headline (job seekers)"
    )
    education = forms.CharField(
        widget=forms.Textarea(attrs={"rows": 3}), required=False,
        label="Education (job seekers)"
        )
    work_experience = forms.CharField(
        widget=forms.Textarea(attrs={"rows": 4}), required=False,
        label="Work experience (job seekers)"
        )
    class Meta:
        model = UserCreationForm.Meta.model
        fields = ("username", "email", "password1", "password2")
        labels = {"email": "Email"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.help_text = ""
        self.fields["email"].required = True


class ContactEmailForm(forms.ModelForm):
    """Private email address; recruiters can email it through 4hire but never see it."""
    class Meta:
        model = User
        fields = ("email",)
        labels = {"email": "Email address"}


class JobSeekerProfileForm(forms.ModelForm):
    class Meta:
        model = JobSeekerProfile
        fields = [
            "headline",
            "skills",
            "education",
            "work_experience",
            "links",
            "visible_to_recruiters",
            "city",
            "zip_code",
            "region",
            "country",
            "commute_radius_miles",
        ]

        
        widgets = {
            "skills": forms.MultipleHiddenInput(),
            "education": forms.Textarea(attrs={"rows": 4}),
            "work_experience": forms.Textarea(attrs={"rows": 6}),
            "links": forms.Textarea(attrs={"rows": 3}),
        }
        help_texts = {
            "skills": "List your skills.",
            "links": "Add additional links (LinkedIn, GitHub, etc.).",
        }
        labels = {
            "zip_code": "ZIP code",
        }

    def clean(self):
        cleaned_data = super().clean()
        radius = cleaned_data.get("commute_radius_miles")
        zip_code = cleaned_data.get("zip_code")

        if radius is not None and not zip_code:
            self.add_error(
                "zip_code",
                "Enter a ZIP code before setting a commute radius.",
            )
        if cleaned_data.get("role") == UserRole.Role.JOB_SEEKER:
            for name in ["headline", "education", "work_experience"]:
                if not cleaned_data.get(name, "").strip():
                    self.add_error(name, "Job seekers must fill this in.")
        return cleaned_data


class RecruiterProfileForm(forms.ModelForm):
    class Meta:
        model = RecruiterProfile
        fields = ["company", "job_title", "company_website", "about"]
        widgets = {
            "about": forms.Textarea(attrs={"rows": 6}),
        }

class CandidateSearchForm(forms.Form):
    city = forms.CharField(required = False, max_length=100)
    region = forms.CharField(required = False, max_length=100)
    country = forms.CharField(required = False, max_length=100)

    skills = forms.ModelMultipleChoiceField(
        required = False,
        queryset = Skill.objects.all(),
        widget = forms.MultipleHiddenInput
    )

    projects = forms.CharField(required = False, max_length=200, help_text="Search for candidates by project keywords.")
    
    def clean(self):
        cleaned_data = super().clean()
        return cleaned_data

class ProjectForm(forms.ModelForm):
    class Meta:
        model = Project
        fields = ["name", "description", "link"]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
        }
