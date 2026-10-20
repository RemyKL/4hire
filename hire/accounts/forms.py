from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.core.validators import URLValidator

from jobs.models import Skill

from .models import JobSeekerProfile, Project, RecruiterProfile, UserRole


def clean_https_link(value):
    link = value.strip()
    if link:
        URLValidator(
            schemes=["https"],
            message="Enter a valid URL starting with https://.",
        )(link)
    return link


class SignUpForm(UserCreationForm):
    role = forms.ChoiceField(
        label="Account Type",
        choices=UserRole.Role.choices,
        widget=forms.RadioSelect,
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
        self.fields["password2"].label = "Password Confirmation"


class ContactEmailForm(forms.ModelForm):
    """Private email address; recruiters can email it through 4hire but never see it."""
    class Meta:
        model = User
        fields = ("email",)
        labels = {"email": "Email Address"}


class JobSeekerProfileForm(forms.ModelForm):
    class Meta:
        model = JobSeekerProfile
        fields = [
            "headline",
            "skills",
            "education",
            "work_experience",
            "visible_to_recruiters",
            "address",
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
        }
        help_texts = {
            "skills": "List your skills.",
        }
        labels = {
            "work_experience": "Work Experience",
            "zip_code": "ZIP Code",
            "commute_radius_miles": "Preferred Commute Radius (Miles)",
            "visible_to_recruiters": "Allow Recruiters To View My Profile",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ("address", "city", "zip_code", "region", "country"):
            self.fields[name].required = True


class ProfileLinkForm(forms.Form):
    link = forms.CharField(
        widget=forms.URLInput(attrs={"form": "add-profile-link"}),
        help_text="Enter a link starting with https://.",
    )

    def clean_link(self):
        return clean_https_link(self.cleaned_data["link"])


class RecruiterProfileForm(forms.ModelForm):
    class Meta:
        model = RecruiterProfile
        fields = ["company", "job_title", "company_website", "about"]
        widgets = {
            "about": forms.Textarea(attrs={"rows": 6}),
        }
        labels = {
            "job_title": "Job Title",
            "company_website": "Company Website",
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
    link = forms.CharField(
        required=False,
        max_length=200,
        widget=forms.URLInput(),
        help_text="Enter a link starting with https://.",
    )

    class Meta:
        model = Project
        fields = ["name", "description", "link"]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
        }

    def clean_link(self):
        return clean_https_link(self.cleaned_data["link"])
