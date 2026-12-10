from django import forms

from .models import LocalAreaEntry

class LocalAreaEntryForm(forms.ModelForm):

    def __init__(self, *args, **kwargs):
        """Show readable, alphabetized categories while retaining model validation."""
        super().__init__(*args, **kwargs)
        self.fields["category"].empty_label = "Choose a category"
        self.fields["category"].queryset = self.fields["category"].queryset.order_by("name")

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
