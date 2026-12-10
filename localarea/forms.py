from django import forms

from .models import LocalAreaEntry

class LocalAreaEntryForm(forms.ModelForm):

    class Meta:
        model = LocalAreaEntry

        fields = [
            "category",
            "title",
            "description",
            "web_link",
            "is_active",
        ]

        widgets = {
            "description": forms.Textarea(
                attrs={"rows": 5}
            ),
        }