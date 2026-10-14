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
    address = forms.CharField(max_length=255, required=False, label="Address (job seekers)")
    city = forms.CharField(max_length=100, required=False, label="City (job seekers)")
    zip_code = forms.CharField(max_length=10, required=False, label="ZIP code (job seekers)")
    region = forms.CharField(max_length=100, required=False, label="Region (job seekers)")
    country = forms.CharField(max_length=100, required=False, label="Country (job seekers)")
    class Meta:
        model = UserCreationForm.Meta.model
        fields = ("username", "email", "password1", "password2")
        labels = {"email": "Email"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.help_text = ""
        self.fields["email"].required = True

    def clean(self):
        cleaned_data = super().clean()
        if cleaned_data.get("role") == UserRole.Role.JOB_SEEKER:
            for name in ("address", "city", "zip_code", "region", "country"):
                if name not in self.errors and not cleaned_data.get(name):
                    self.add_error(name, "Job seekers must fill this in.")
        return cleaned_data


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
            "links": forms.Textarea(attrs={"rows": 3}),
        }
        help_texts = {
            "skills": "List your skills.",
            "links": "Enter one link per line. Each link must start with https://.",
        }
        labels = {
            "zip_code": "ZIP code",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["links"].strip = False
        for name in ("address", "city", "zip_code", "region", "country"):
            self.fields[name].required = True

    def clean_links(self):
        links = []
        for line_number, line in enumerate(self.cleaned_data["links"].splitlines(), start=1):
            if not line.strip():
                continue
            try:
                links.append(clean_https_link(line))
            except forms.ValidationError as error:
                raise forms.ValidationError(
                    f"Line {line_number}: {' '.join(error.messages)}"
                ) from error
        return "\n".join(links)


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
