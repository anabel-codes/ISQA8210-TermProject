"""US-16 and US-18: the visitor inquiry form. Failed email deliveries are retained for administrator recovery."""

from django import forms


class RecoveryFilterForm(forms.Form):
    """Validate private recovery filters before querying or paginating messages."""
    q = forms.CharField(required=False, max_length=200, label="Search messages", widget=forms.TextInput(attrs={"type": "search", "placeholder": "Search all records", "autocomplete": "off"}))
    status = forms.ChoiceField(required=False, choices=[
        ("", "All messages"), ("pending", "Awaiting resend"), ("sent", "Resent to office"),
    ])
    order = forms.ChoiceField(required=False, label="Sort messages", choices=[
        ("", "Newest first"), ("oldest", "Oldest first"), ("name", "Sender A–Z"),
    ])
    per = forms.TypedChoiceField(required=False, coerce=int, empty_value=20,
                                 label="Rows per page", choices=[(n, str(n)) for n in (5, 10, 20, 25, 50)])


    def __init__(self, data=None, *args, **kwargs):
        """Keep the selected page size consistent with the server-side default."""
        if data is not None and not data.get("per"):
            data = data.copy()
            data["per"] = "20"
        super().__init__(data, *args, **kwargs)


class InquiryForm(forms.Form):
    contact_website = forms.CharField(required=False, max_length=200)
    name = forms.CharField(
        max_length=100, label="Your name",
        error_messages={"required": "Enter your name so the office knows who to reply to."},
    )
    email = forms.EmailField(
        max_length=254, label="Your email",
        error_messages={
            "required": "Enter your email address so the office can reply.",
            "invalid": "That email address does not look right. Check it and try again, for example name@example.com.",
        },
    )
    message = forms.CharField(
        max_length=2000, label="Message", widget=forms.Textarea,
        error_messages={"required": "Write a short message for the office."},
    )

    def clean(self):
        """Reject the hidden spam trap and keep delivery data limited to visitor fields."""
        data = super().clean()
        if data.pop("contact_website", ""):
            raise forms.ValidationError("Your message could not be submitted. Please reload the page and try again.")
        return data
