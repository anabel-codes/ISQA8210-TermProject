from django import forms
from django.contrib.auth import get_user_model

from .audit import who
from .models import AuditLog


class AdministratorChoiceField(forms.ModelChoiceField):
    def label_from_instance(self, user):
        return f"{who(user)} ({user.username})"


class ActivityFilterForm(forms.Form):
    administrator = AdministratorChoiceField(
        queryset=get_user_model().objects.none(), required=False, empty_label="All administrators",
    )
    action = forms.ChoiceField(required=False)
    when = forms.ChoiceField(required=False, choices=[
        ("", "Any time"), ("today", "Today"), ("7", "Last 7 days"),
        ("30", "Last 30 days"), ("month", "This month"), ("range", "Picked date range"),
    ])
    start = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}))
    end = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}))
    q = forms.CharField(required=False, label="Search", max_length=200)
    listing = forms.IntegerField(required=False, min_value=1, widget=forms.HiddenInput())
    per = forms.TypedChoiceField(
        required=False, coerce=int, empty_value=10, label="Rows per page",
        choices=[(n, str(n)) for n in (5, 10, 25, 50)],
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["administrator"].queryset = get_user_model().objects.filter(
            auditlog__isnull=False,
        ).distinct().order_by("username")
        actions = AuditLog.objects.order_by("action").values_list("action", flat=True).distinct()
        self.fields["action"].choices = [("", "All actions"), ("sessions", "Log ins and log outs")] + [
            (action, action.replace("_", " ").capitalize()) for action in actions
        ]

    def clean(self):
        data = super().clean()
        if data.get("when") == "range":
            for field in ("start", "end"):
                if not data.get(field) and field not in self.errors:
                    self.add_error(field, "Pick a date.")
            if data.get("start") and data.get("end") and data["start"] > data["end"]:
                self.add_error("end", "End date must be on or after the start date.")
        return data
