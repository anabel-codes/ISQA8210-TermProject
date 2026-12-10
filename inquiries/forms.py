"""US-16 and US-18: the visitor inquiry form. Failed email deliveries are retained for administrator recovery."""

from django import forms


class RecoveryFilterForm(forms.Form):
    """Validate private recovery filters before querying or paginating messages."""
    q = forms.CharField(required=False, max_length=200, label="Search messages")
    status = forms.ChoiceField(required=False, choices=[
        ("", "All messages"), ("pending", "Awaiting resend"), ("sent", "Resent to office"),
    ])
    order = forms.ChoiceField(required=False, label="Sort messages", choices=[
        ("", "Newest first"), ("oldest", "Oldest first"), ("name", "Sender A–Z"),
    ])


class InquiryForm(forms.Form):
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
