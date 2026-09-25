from django import forms

from .models import Skill

class JobSearchForm(forms.Form):
    title = forms.CharField(required = False, max_length=255)
    company = forms.CharField(required = False, max_length=255)

    salary_minimum = forms.DecimalField(required = False, min_value=0, max_digits=10, decimal_places=2)
    salary_maximum = forms.DecimalField(required = False, min_value=0, max_digits=10, decimal_places=2)

    city = forms.CharField(required = False, max_length=100)
    region = forms.CharField(required = False, max_length=100)
    country = forms.CharField(required = False, max_length=100)

    work_type = forms.ChoiceField(
        required = False,
        choices = [
            ("", "Any"),
            ("remote", "Remote"),
            ("on-site", "On-site"),
        ]
    )

    visa_sponsorship = forms.ChoiceField(
        required = False,
        choices = [
            ("", "Any"),
            ("yes", "Yes"),
            ("no", "No"),
        ]
    )

    skills = forms.ModelMultipleChoiceField(
        required = False,
        queryset = Skill.objects.all(),
        widget = forms.MultipleHiddenInput
    )

    def clean(self):
        cleaned_data = super().clean()

        minimum_salary = cleaned_data.get("salary_minimum")
        maximum_salary = cleaned_data.get("salary_maximum")

        if (minimum_salary is not None and maximum_salary is not None and minimum_salary > maximum_salary):
            self.add_error("salary_minimum", "Minimum salary cannot be greater than maximum salary.")


        return cleaned_data

