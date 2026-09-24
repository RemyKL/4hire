from django import forms
from django.forms import BaseInlineFormSet, inlineformset_factory
from jobs.models import Skill
from django.contrib.auth.forms import UserCreationForm

from .models import JobSeekerProfile, RecruiterProfile, UserRole, Project


class SignUpForm(UserCreationForm):
    role = forms.ChoiceField(
        label="Account type",
        choices=UserRole.Role.choices,
        widget=forms.RadioSelect,
    )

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
            "visible_to_recruiters",
        ]
        widgets = {
            "skills": forms.MultipleHiddenInput,
            "education": forms.Textarea(attrs={"rows": 4}),
            "work_experience": forms.Textarea(attrs={"rows": 6}),
            "links": forms.Textarea(attrs={"rows": 3}),
        }
        help_texts = {
            "skills": "Search the shared catalog and select your skills.",
            "links": "Add additional links (LinkedIn, GitHub, etc.).",
        }


class RecruiterProfileForm(forms.ModelForm):
    class Meta:
        model = RecruiterProfile
        fields = ["company", "job_title", "company_website", "about"]
        widgets = {
            "about": forms.Textarea(attrs={"rows": 6}),
        }


class OwnedProjectFormSet(BaseInlineFormSet):
    def clean(self):
        super().clean()
        for form in self.forms:
            project = form.cleaned_data.get('id')
            if project and project.profile_id != self.instance.pk:
                raise forms.ValidationError('You can only edit your own projects.')


ProjectFormSet = inlineformset_factory(
    JobSeekerProfile, Project, formset=OwnedProjectFormSet,
    fields=('title', 'description', 'url'), extra=1, can_delete=True,
    max_num=20, validate_max=True, absolute_max=40,
    widgets={'description': forms.Textarea(attrs={'rows': 3})},
)


class CandidateSearchForm(forms.Form):
    skills = forms.ModelMultipleChoiceField(queryset=Skill.objects.all(), required=False,
                                           widget=forms.MultipleHiddenInput)
    location = forms.CharField(max_length=200, required=False, label='City, region, or country')
    projects = forms.CharField(max_length=200, required=False, label='Project keyword or phrase')
    radius = forms.IntegerField(min_value=1, max_value=500, required=False, label='Radius (miles)')
    center = forms.CharField(max_length=64, required=False, widget=forms.HiddenInput)

    def clean(self):
        data = super().clean()
        if data.get('radius') and not data.get('center'):
            self.add_error('radius', 'Choose and confirm a search center first.')
        return data


class LocationLookupForm(forms.Form):
    mode = forms.ChoiceField(choices=[('address', 'Address'), ('city', 'City only')], label='Location detail')
    query = forms.CharField(max_length=500, label='Location',
        help_text='Include the country. For an address, include the house number and street. Do not include an apartment number.')
