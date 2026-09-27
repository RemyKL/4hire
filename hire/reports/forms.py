from django import forms
from .models import Report


class ReportForm(forms.ModelForm):
    class Meta:
        model = Report
        fields = ["reason", "description"]
        widgets = {
            "reason": forms.TextInput(attrs={
                "placeholder": "Example: Spam or misleading information",
            }),
            "description": forms.Textarea(attrs={
                "rows": 5,
                "placeholder": "Explain what happened.",
            }),
        }