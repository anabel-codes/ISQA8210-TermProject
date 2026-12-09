"""Read-only administrator activity history and filtered CSV export."""

import csv
from datetime import timedelta

from django.core.paginator import Paginator
from django.db.models import Q
from django.http import HttpResponse, HttpResponseBadRequest
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.http import require_GET

from accounts.mixins import admin_required
from listings.models import Listing

from .audit import who
from .forms import ActivityFilterForm
from .models import AuditLog


def label_items(events):
    """Resolve listing labels in one query, retaining a fallback for older records."""
    addresses = dict(Listing.objects.filter(
        pk__in=[event.entity_id for event in events if event.entity_name == "Listing"],
    ).values_list("pk", "street_address"))
    for event in events:
        event.actor = f"{who(event.administrator)} ({event.administrator.username})"
        event.item = f"{event.entity_name} #{event.entity_id}"
        if event.entity_name == "Listing" and event.entity_id in addresses:
            event.item += f": {addresses[event.entity_id]}"
    return events


def csv_cell(value):
    """Keep user-entered text from being interpreted as spreadsheet formulas."""
    value = str(value)
    return "'" + value if value.lstrip().startswith(("=", "+", "-", "@")) else value


@admin_required
@require_GET
def audit_log(request):
    form = ActivityFilterForm(request.GET)
    events = AuditLog.objects.select_related("administrator").order_by("-date_time", "-pk")
    if form.is_valid():
        data = form.cleaned_data
        if data["administrator"]:
            events = events.filter(administrator=data["administrator"])
        if data["action"] == "sessions":
            events = events.filter(action__in=["login", "logout"])
        elif data["action"]:
            events = events.filter(action=data["action"])
        if data["listing"]:
            events = events.filter(entity_name="Listing", entity_id=data["listing"])
        today = timezone.localdate()
        when = data["when"]
        start = end = None
        if when == "today":
            start = end = today
        elif when in ("7", "30"):
            start, end = today - timedelta(days=int(when) - 1), today
        elif when == "month":
            start, end = today.replace(day=1), today
        elif when == "range":
            start, end = data["start"], data["end"]
        if start:
            events = events.filter(date_time__date__gte=start, date_time__date__lte=end)
        if data["q"]:
            term = data["q"]
            listing_ids = Listing.objects.filter(street_address__icontains=term).values("pk")
            events = events.filter(
                Q(change_summary__icontains=term) | Q(action__icontains=term)
                | Q(entity_name__icontains=term) | Q(administrator__username__icontains=term)
                | Q(administrator__first_name__icontains=term) | Q(administrator__last_name__icontains=term)
                | Q(entity_name="Listing", entity_id__in=listing_ids)
            )
    else:
        events = events.none()
        if request.GET.get("format") == "csv":
            return HttpResponseBadRequest("Correct the activity filters before exporting.")
    if request.GET.get("format") == "csv":
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = 'attachment; filename="activity.csv"'
        writer = csv.writer(response)
        writer.writerow(["When (America/Chicago)", "Who", "Action", "Item", "What changed"])
        for event in label_items(list(events)):
            writer.writerow([csv_cell(value) for value in (
                timezone.localtime(event.date_time).isoformat(), event.actor, event.action,
                event.item, event.change_summary,
            )])
        return response
    per = form.cleaned_data.get("per", 10) if form.is_valid() else 10
    page = Paginator(events, per).get_page(request.GET.get("page"))
    page.object_list = label_items(list(page.object_list))
    keep = request.GET.copy()
    keep.pop("page", None)
    keep.pop("format", None)
    return render(request, "manage/audit_log.html", {
        "form": form, "page": page, "keep": keep.urlencode(), "nav": "activity",
    })
