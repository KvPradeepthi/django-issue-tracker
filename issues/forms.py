from django import forms

from .models import Issue


class IssueForm(forms.ModelForm):
    class Meta:
        model = Issue
        fields = ["title", "description", "priority", "status"]
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "Summarize the issue"}),
            "description": forms.Textarea(
                attrs={"rows": 5, "placeholder": "Add details (optional)"}
            ),
        }
