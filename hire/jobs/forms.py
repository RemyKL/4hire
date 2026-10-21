from django import forms

from .models import Skill, Job

class JobSearchForm(forms.Form):
    title = forms.CharField(required = False, max_length=255)
    company = forms.CharField(required = False, max_length=255)

    salary_minimum = forms.DecimalField(label="Salary Minimum", required = False, min_value=0, max_digits=10, decimal_places=2)
    salary_maximum = forms.DecimalField(label="Salary Maximum", required = False, min_value=0, max_digits=10, decimal_places=2)

    city = forms.CharField(required = False, max_length=100)
    region = forms.CharField(required = False, max_length=100)
    country = forms.CharField(required = False, max_length=100)

    work_type = forms.ChoiceField(
        label="Work Type",
        required = False,
        choices = [
            ("", "Any"),
            ("remote", "Remote"),
            ("on-site", "On-site"),
        ]
    )

    visa_sponsorship = forms.ChoiceField(
        label="Visa Sponsorship",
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


class JobForm(forms.ModelForm):
    class Meta:
        model = Job
        fields = [
            "title",
            "company",
            "description",
            "skills",
            "address",
            "city",
            "zip_code",
            "region",
            "country",
            "salary_minimum",
            "salary_maximum",
            "remote",
            "visa_sponsorship",
        ]
        widgets = {
            "skills": forms.MultipleHiddenInput(),
        }
        labels = {
            "zip_code": "ZIP Code",
            "salary_minimum": "Salary Minimum",
            "salary_maximum": "Salary Maximum",
            "visa_sponsorship": "Visa Sponsorship",
        }

    def clean(self):
        cleaned_data = super().clean()

        minimum = cleaned_data.get("salary_minimum")
        maximum = cleaned_data.get("salary_maximum")

        if (
            minimum is not None
            and maximum is not None
            and minimum > maximum
        ):
            self.add_error(
                "salary_maximum",
                "Maximum salary must be at least the minimum.",
            )

        if cleaned_data.get("remote") is False:
            for name in ("address", "city", "zip_code", "region", "country"):
                if not cleaned_data.get(name) and name not in self.errors:
                    self.add_error(name, "This field is required for on-site jobs.")

        return cleaned_data

class SkillCreationForm(forms.ModelForm):
    class Meta:
        model = Skill
        fields = ["name"]

    def clean_name(self):
        name = self.cleaned_data.get("name")
        if not name:
            raise forms.ValidationError("Enter a skill name")

        return name

