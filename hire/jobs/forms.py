from django import forms

from .models import Job, Skill


class JobSearchForm(forms.Form):
    title = forms.CharField(required=False, max_length=200, label='Job title')
    location = forms.CharField(
        required=False, max_length=120, help_text='City, region, or country.',
    )
    skills = forms.ModelMultipleChoiceField(
        queryset=Skill.objects.all(), required=False,
        widget=forms.MultipleHiddenInput,
        help_text='Jobs must include every selected skill.',
    )
    salary_min = forms.IntegerField(
        required=False, min_value=0, max_value=2147483647,
        label='Minimum salary (USD/year)',
    )
    salary_max = forms.IntegerField(
        required=False, min_value=0, max_value=2147483647,
        label='Maximum salary (USD/year)',
    )
    work_arrangement = forms.ChoiceField(
        required=False,
        choices=[('', 'Any')] + list(Job.WorkArrangement.choices),
    )
    visa_sponsorship = forms.ChoiceField(
        required=False, choices=[('', 'Any'), ('yes', 'Yes'), ('no', 'No')],
    )

    def clean(self):
        data = super().clean()
        minimum, maximum = data.get('salary_min'), data.get('salary_max')
        if minimum is not None and maximum is not None and minimum > maximum:
            self.add_error('salary_max', 'Maximum salary must be at least the minimum.')
        return data
