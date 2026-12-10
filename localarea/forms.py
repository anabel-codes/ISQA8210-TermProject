from django import forms

from .models import LocalAreaEntry, LocalAreaCategory


class LocalAreaFilterForm(forms.Form):
    """Validate table search, filters, sorting and bounded page sizes."""
    q = forms.CharField(required=False, max_length=200, label="Search entries", widget=forms.TextInput(attrs={"type": "search", "placeholder": "Search all records", "autocomplete": "off"}))
    category = forms.ModelChoiceField(queryset=LocalAreaCategory.objects.order_by("name"),
                                     required=False, empty_label="All categories")
    status = forms.ChoiceField(required=False, choices=[("", "All entries"), ("active", "Active"), ("hidden", "Hidden")])
    order = forms.ChoiceField(required=False, label="Sort entries", choices=[
        ("", "Category A–Z"), ("title", "Title A–Z"), ("title_desc", "Title Z–A"),
        ("newest", "Recently updated"), ("oldest", "Oldest update"), ("editor", "Editor A–Z"),
    ])
    per = forms.TypedChoiceField(required=False, coerce=int, empty_value=10,
                                 label="Rows per page", choices=[(n, str(n)) for n in (5, 10, 25, 50)])

    def __init__(self, data=None, *args, **kwargs):
        """Keep the selected page size consistent with the server-side default."""
        if data is not None and not data.get("per"):
            data = data.copy()
            data["per"] = "10"
        super().__init__(data, *args, **kwargs)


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
