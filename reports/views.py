"""Read-only administrator activity history and filtered CSV export."""

import csv
import calendar
from datetime import date, datetime, timedelta

from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.db.models.functions import TruncMonth
from django.http import HttpResponse, HttpResponseBadRequest
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.http import require_GET

from accounts.mixins import admin_required
from listings.models import Listing, Neighborhood, PriceRange, PropertyType

from .audit import who
from .forms import ActivityFilterForm
from .models import AuditLog, SearchLog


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
        # Only these fixed column names may control ordering, including CSV export.
        ordering = {
            "oldest": ("date_time", "pk"),
            "administrator": ("administrator__username", "-date_time", "-pk"),
            "action": ("action", "-date_time", "-pk"),
        }.get(data["order"], ("-date_time", "-pk"))
        events = events.order_by(*ordering)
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


def month_choices():
    """Months that have completed searches, newest first, always including the current month."""
    current = timezone.localdate().replace(day=1)
    months = {current}
    for stamp in (SearchLog.objects.filter(is_completed=True)
                  .annotate(m=TruncMonth("date_time")).values_list("m", flat=True).distinct()):
        months.add(timezone.localtime(stamp).date().replace(day=1))
    return sorted(months, reverse=True)


def parse_month(text):
    """Return the first day of the month in `text` (YYYY-MM), or this month when it is blank or invalid."""
    try:
        picked = datetime.strptime(text or "", "%Y-%m").date()
    except ValueError:
        return timezone.localdate().replace(day=1)
    return picked.replace(day=1)


def tally(rows, field, everything):
    """Count completed searches per lookup row, listing every row even when its count is zero."""
    counts = {row[field]: row["n"] for row in rows.exclude(**{field: None}).values(field).annotate(n=Count("pk"))}
    return [(item.name, counts.get(item.pk, 0)) for item in everything]


@admin_required
@require_GET
def search_report(request):
    """US-21 and US-22: completed visitor searches for one month, by home type, neighborhood and price range."""
    choices = month_choices()
    month = parse_month(request.GET.get("month"))
    first = timezone.make_aware(datetime.combine(month, datetime.min.time()))
    days = calendar.monthrange(month.year, month.month)[1]
    last = timezone.make_aware(datetime.combine(month + timedelta(days=days), datetime.min.time()))
    rows = SearchLog.objects.filter(is_completed=True, date_time__gte=first, date_time__lt=last)
    by_type = tally(rows, "property_type", PropertyType.objects.order_by("name"))
    by_hood = tally(rows, "neighborhood", Neighborhood.objects.order_by("name"))
    by_price = tally(rows, "price_range", PriceRange.objects.order_by("lower_value"))
    per_day = [0] * days
    for stamp in rows.values_list("date_time", flat=True):
        per_day[timezone.localtime(stamp).day - 1] += 1
    total = sum(per_day)
    label = month.strftime("%B %Y")
    if request.GET.get("format") == "csv":
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = f'attachment; filename="search-report-{month:%Y-%m}.csv"'
        writer = csv.writer(response)
        writer.writerow(["Month", label])
        writer.writerow(["Completed searches", total])
        writer.writerow([])
        for title, table in (("Home type", by_type), ("Neighborhood", by_hood), ("Price range", by_price)):
            writer.writerow([title, "Searches"])
            writer.writerows(table)
            writer.writerow([])
        writer.writerow(["Day", "Searches"])
        writer.writerows((date(month.year, month.month, d + 1).isoformat(), n) for d, n in enumerate(per_day))
        return response
    previous_month = (month - timedelta(days=1)).replace(day=1)
    next_month = month + timedelta(days=days)
    choices = sorted(set(choices) | {month}, reverse=True)
    return render(request, "manage/search_report.html", {
        "previous_month": previous_month, "next_month": next_month,
        "can_next": next_month <= timezone.localdate().replace(day=1),
        "filter_totals": [("Used home type", sum(n for _, n in by_type)), ("Used neighborhood", sum(n for _, n in by_hood)), ("Used price range", sum(n for _, n in by_price))],
        "nav": "searches", "month": month, "label": label, "months": choices, "total": total,
        "tables": [("Home type", by_type), ("Neighborhood", by_hood), ("Price range", by_price)],
        "per_day": [(d + 1, n) for d, n in enumerate(per_day)], "busiest": max(per_day) if total else 0,
    })
