"""Admin views under /manage/ (listings page after log in, US-03 add listing)."""

from django.contrib import messages
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, Q
from django.http import HttpResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_http_methods, require_POST

from accounts.mixins import admin_required
from reports.audit import record

from . import photos
from .forms import ListingForm, ListingPriceForm, ListingStatusForm, PhotoSetForm, clean_rich_text
from .models import Listing, ListingPhoto, ListingStatus, Neighborhood, PriceRange, PropertyType

PER_PAGE = (10, 25, 50)
SORTS = {
    "new": ("-date_created", "Newest first"),
    "old": ("date_created", "Oldest first"),
    "updated": ("-date_updated", "Recently changed"),
    "updated_old": ("date_updated", "Least recently changed"),
    "price_hi": ("-price", "Price, high to low"),
    "price_lo": ("price", "Price, low to high"),
    "addr": ("street_address", "Address, A to Z"),
    "addr_desc": ("-street_address", "Address, Z to A"),
}
# Column header -> (ascending key, descending key). Clicking a header toggles between them.
HEADER_SORTS = {
    "property": ("addr", "addr_desc"),
    "price": ("price_lo", "price_hi"),
    "changed": ("updated_old", "updated"),
}


def status_counts():
    """Count active listings by status and report the separate hidden-listing total."""
    rows = Listing.objects.filter(is_active=True).values("current_status__name").annotate(n=Count("id"))
    counts = {r["current_status__name"]: r["n"] for r in rows}
    return {
        "active": sum(counts.values()),
        "available": counts.get(ListingStatus.AVAILABLE, 0),
        "pending": counts.get(ListingStatus.PENDING, 0),
        "sold": counts.get(ListingStatus.SOLD, 0),
        "hidden": Listing.objects.filter(is_active=False).count(),
    }


@admin_required
def admin_listing_list(request):
    """Handle protected GET listing search, whitelisted sorting, filters and pagination."""
    tab = "hidden" if request.GET.get("tab") == "hidden" else "active"
    qs = Listing.objects.select_related("property_type", "neighborhood", "current_status")
    qs = qs.filter(is_active=(tab == "active"))

    q = request.GET.get("q", "").strip()
    hood = request.GET.get("hood", "")
    ptype = request.GET.get("type", "")
    status = request.GET.get("status", "")
    band = request.GET.get("band", "")
    sort = request.GET.get("sort", "new")
    if sort not in SORTS:
        sort = "new"
    if q:
        qs = qs.filter(
            Q(street_address__icontains=q) | Q(zip_code__startswith=q) | Q(neighborhood__name__icontains=q)
        )
    if band.isdigit():
        qs = qs.filter(price_range_id=int(band))
    if hood:
        qs = qs.filter(neighborhood__name=hood)
    if ptype:
        qs = qs.filter(property_type__name=ptype)
    if status:
        qs = qs.filter(current_status__name=status)
    qs = qs.order_by(SORTS[sort][0], "-pk")

    try:
        per = int(request.GET.get("per", PER_PAGE[0]))
    except ValueError:
        per = PER_PAGE[0]
    per = per if per in PER_PAGE else PER_PAGE[0]
    page = Paginator(qs, per).get_page(request.GET.get("page"))

    keep = request.GET.copy()
    keep.pop("page", None)
    nosort = keep.copy()
    nosort.pop("sort", None)
    heads = {}
    for name, (asc, desc) in HEADER_SORTS.items():
        nxt = desc if sort == asc else asc
        heads[name] = {
            "sort": nxt,
            "state": "ascending" if sort == asc else "descending" if sort == desc else "none",
        }
    return render(request, "manage/listing_list.html", {
        "page": page,
        "tab": tab,
        "counts": status_counts(),
        "filters": {"q": q, "hood": hood, "type": ptype, "status": status, "band": band, "sort": sort, "per": per},
        "filtered": bool(q or hood or ptype or status or band.isdigit()),
        "bands": PriceRange.objects.all(),
        "heads": heads,
        "hoods": Neighborhood.objects.all(),
        "types": PropertyType.objects.all(),
        "statuses": [ListingStatus.AVAILABLE, ListingStatus.PENDING, ListingStatus.SOLD],
        "sorts": [(k, v[1]) for k, v in SORTS.items()],
        "per_page": PER_PAGE,
        "keep": keep.urlencode(),
        "keep_nosort": nosort.urlencode(),
        "nav": "listings",
    })


@admin_required
def listing_create(request):
    """Render the protected form on GET; validate POST and atomically save the owner, Available status and audit event."""
    posting = request.method == "POST"
    form = ListingForm(request.POST if posting else None)
    photo_form = PhotoSetForm(request.POST if posting else None, request.FILES if posting else None)
    listing_ok = form.is_valid() if request.method == "POST" else False
    photos_ok = photo_form.is_valid() if request.method == "POST" else False
    if request.method == "POST" and listing_ok and photos_ok:
        listing = form.save(commit=False)
        listing.current_status = ListingStatus.objects.get(name=ListingStatus.AVAILABLE)
        listing.administrator = request.user
        listing.last_modified_by = request.user
        with photos.photo_transaction() as new_files:
            listing.save()
            record(
                request.user, "created", "Listing", listing.pk,
                f"Added {listing.street_address} at ${listing.price:,.0f}",
            )
            save_photo_set(listing, photo_form, new_files)
            record(request.user, "photos_saved", "Listing", listing.pk, f"Saved four photos for {listing.street_address}.")
        messages.success(request, "Listing saved. It is on the public site as Available.")
        return redirect("listings_admin:list")
    if request.method == "POST" and (form.errors or photo_form.errors):
        messages.error(request, "The listing was not saved. Check the marked fields and try again.")
    return render(request, "manage/listing_form.html", {
        "form": form,
        "photo_form": photo_form,
        "error_count": len(form.errors) + len(photo_form.errors),
        "nav": "add",
        "type_names": {str(t.pk): t.name for t in PropertyType.objects.all()},
        "hood_names": {str(h.pk): h.name for h in Neighborhood.objects.all()},
    })


@admin_required
@require_http_methods(["GET"])
def listing_detail(request, pk):
    """Review a listing in management, including listings hidden from the public."""
    listing = get_object_or_404(Listing.objects.select_related(
        "property_type", "neighborhood", "price_range", "current_status",
        "administrator", "last_modified_by",
    ).prefetch_related("photos"), pk=pk)
    return listing_action_response(request, "detail", listing, description=clean_rich_text(listing.description))


def listing_action_response(request, action, listing, **context):
    """Render the same listing content in a dialog or a standalone page."""
    modal = request.headers.get("X-Listing-Dialog") == "1"
    template = "manage/partials/listing_dialog_content.html" if modal else "manage/listing_action.html"
    status = 422 if modal and request.method == "POST" else 200
    return render(request, template, {
        "action": action, "listing": listing, "nav": "listings", "modal": modal, **context,
    }, status=status)


def listing_change_saved(request):
    # Leave the flash message for the table reload, which retains the current filters.
    if request.headers.get("X-Listing-Dialog") == "1":
        return HttpResponse(status=204)
    return redirect("listings_admin:list")


@admin_required
@require_http_methods(["GET", "POST"])
def listing_status(request, pk):
    """Change an active listing's status and record the administrator's action."""
    if request.method == "POST":
        form = ListingStatusForm(request.POST)
        with transaction.atomic():
            listing = get_object_or_404(Listing.active.select_for_update(), pk=pk)
            if form.is_valid():
                status = form.cleaned_data["status"]
                date_sold = form.cleaned_data["date_sold"]
                old_status = listing.current_status
                old_date = listing.date_sold
                if (status, date_sold) != (old_status, old_date):
                    listing.current_status = status
                    listing.date_sold = date_sold
                    if status.name != ListingStatus.AVAILABLE:
                        listing.is_featured = False
                    listing.last_modified_by = request.user
                    listing.save(update_fields=[
                        "current_status", "date_sold", "is_featured",
                        "last_modified_by", "date_updated",
                    ])
                    summary = f"{listing.street_address}: {old_status} → {status}."
                    if old_date != date_sold:
                        summary += f" Sale date: {old_date or 'unset'} → {date_sold or 'unset'}."
                    record(request.user, "status_changed", "Listing", listing.pk, summary)
                    messages.success(request, "Listing status saved.")
                else:
                    messages.info(request, "The listing status and sale date are unchanged.")
                return listing_change_saved(request)
    else:
        listing = get_object_or_404(Listing.active, pk=pk)
        form = ListingStatusForm(initial={
            "status": listing.current_status_id, "date_sold": listing.date_sold,
        })

    return listing_action_response(request, "status", listing, form=form, sold_status=ListingStatus.SOLD)


@admin_required
@require_http_methods(["GET", "POST"])
def listing_hide(request, pk):
    """Confirm and hide one active Sold listing, preserving its sale and photos."""
    with transaction.atomic():
        listing = get_object_or_404(Listing.active.select_for_update(), pk=pk)
        if listing.current_status.name != ListingStatus.SOLD:
            return HttpResponseBadRequest("Only Sold listings can be hidden.")
        if request.method == "POST":
            listing.is_active = False
            listing.is_featured = False
            listing.last_modified_by = request.user
            listing.save(update_fields=[
                "is_active", "is_featured", "last_modified_by", "date_updated",
            ])
            record(
                request.user, "hidden", "Listing", listing.pk,
                f"Hid {listing.street_address} from the public site. Sold listing retained.",
            )
            messages.success(request, "Listing hidden from the public site. Its sale date and photos are kept.")
            return redirect(reverse("listings_admin:list") + "?tab=hidden")
    return render(request, "manage/listing_hide.html", {
        "listing": listing, "nav": "listings",
    })


@admin_required
@require_http_methods(["GET", "POST"])
def listing_reactivate(request, pk):
    """Confirm and restore the same hidden listing as Available with an audit event."""
    if request.method == "POST":
        with transaction.atomic():
            listing = get_object_or_404(
                Listing.objects.select_for_update().filter(is_active=False), pk=pk,
            )
            old_status = listing.current_status
            old_date = listing.date_sold
            listing.is_active = True
            listing.current_status = ListingStatus.objects.get(name=ListingStatus.AVAILABLE)
            listing.date_sold = None
            listing.last_modified_by = request.user
            listing.save(update_fields=[
                "is_active", "current_status", "date_sold", "last_modified_by", "date_updated",
            ])
            record(
                request.user, "reactivated", "Listing", listing.pk,
                f"Showed {listing.street_address} again: {old_status} → Available. "
                f"Sale date: {old_date or 'unset'} → unset.",
            )
        messages.success(request, "Listing is on the public site again as Available.")
        return redirect("listings_admin:list")
    listing = get_object_or_404(Listing.objects.filter(is_active=False), pk=pk)
    return render(request, "manage/listing_reactivate.html", {
        "listing": listing, "nav": "listings",
    })


@admin_required
@require_http_methods(["GET", "POST"])
def listing_price(request, pk):
    """Change an active listing's asking price and band with an atomic audit event."""
    if request.method == "POST":
        form = ListingPriceForm(request.POST)
        with transaction.atomic():
            listing = get_object_or_404(Listing.active.select_for_update(), pk=pk)
            if form.is_valid():
                price = form.cleaned_data["price"]
                old_price = listing.price
                if price != old_price:
                    listing.price = price
                    listing.last_modified_by = request.user
                    listing.save(update_fields=[
                        "price", "price_range", "last_modified_by", "date_updated",
                    ])
                    record(
                        request.user, "price_changed", "Listing", listing.pk,
                        f"{listing.street_address}: ${old_price:,.2f} to ${price:,.2f}.",
                    )
                    messages.success(request, "Listing price saved.")
                else:
                    messages.info(request, "The listing price is unchanged.")
                return listing_change_saved(request)
    else:
        listing = get_object_or_404(Listing.active, pk=pk)
        form = ListingPriceForm(initial={"price": f"{listing.price:,.0f}"})
    return listing_action_response(request, "price", listing, form=form,
        price_bands=list(PriceRange.objects.values("name", "lower_value", "upper_value")))


def save_photo_set(listing, photo_form, new_files):
    """Save the validated uploads and keep every slot that has no new file.

    Call inside photos.photo_transaction(). Track new files for rollback cleanup;
    remove the old files only after the database commit succeeds.
    """
    prepared = {
        n: photos.resized_jpeg(photo_form.cleaned_data[f"photo_{n}"])
        for n in PhotoSetForm.SLOTS if photo_form.cleaned_data.get(f"photo_{n}")
    }
    if not prepared:
        return ()
    replaced = listing.photos.filter(display_order__in=prepared)
    old_files = [photo.image_file for photo in replaced]
    replaced.delete()
    for n, image in prepared.items():
        photo = ListingPhoto(
            listing=listing, display_order=n,
            alternative_text=photo_form.cleaned_data[f"alt_{n}"],
        )
        photo.image_file.save(f"listing-{listing.pk}-photo-{n}.jpg", image, save=False)
        new_files.append((photo.image_file.storage, photo.image_file.name))
        photo.save()
    transaction.on_commit(lambda: [f.delete(save=False) for f in old_files if f.name], robust=True)
    return tuple(prepared)


@admin_required
@require_http_methods(["GET", "POST"])
def listing_photos(request, pk):
    """Update selected photo slots while preserving a complete gallery."""
    if request.method == "POST":
        with photos.photo_transaction() as new_files:
            listing = get_object_or_404(Listing.objects.select_for_update(), pk=pk)
            existing = {p.display_order: p for p in listing.photos.all() if p.image_file}
            photo_form = PhotoSetForm(request.POST, request.FILES, existing_descriptions={
                slot: photo.alternative_text for slot, photo in existing.items()
            })
            if photo_form.is_valid():
                saved = save_photo_set(listing, photo_form, new_files)
                if saved:
                    listing.last_modified_by = request.user
                    listing.save(update_fields=["last_modified_by", "date_updated"])
                    slots = ", ".join(map(str, saved))
                    record(request.user, "photos_saved", "Listing", listing.pk,
                           f"Saved photo slots {slots} for {listing.street_address}.")
                    messages.success(request, "Photo saved." if len(saved) == 1 else "Photos saved.")
                else:
                    messages.info(request, "No new photos were selected.")
                return redirect("listings_admin:list")
        messages.error(request, "The photos were not saved. Check the marked fields and try again.")
    else:
        listing = get_object_or_404(Listing, pk=pk)
        existing = {p.display_order: p for p in listing.photos.all() if p.image_file}
        photo_form = PhotoSetForm()
    return render(request, "manage/listing_photos.html", {
        "listing": listing, "photo_form": photo_form, "existing": existing,
        "nav": "listings",
    })


@admin_required
@require_POST
def set_featured(request, pk):
    """Atomically feature one Available home and audit every changed listing."""
    with transaction.atomic():
        # Lock in a consistent order so simultaneous administrator requests cannot
        # clear a newer selection. The database also enforces one featured home.
        list(Listing.objects.select_for_update().order_by("pk").values_list("pk", flat=True))
        listing = get_object_or_404(
            Listing.objects.filter(is_active=True, current_status__name=ListingStatus.AVAILABLE), pk=pk,
        )
        if listing.is_featured:
            messages.info(request, "This home is already featured.")
        else:
            for previous in Listing.objects.filter(is_featured=True):
                previous.is_featured = False
                previous.last_modified_by = request.user
                previous.save(update_fields=["is_featured", "last_modified_by", "date_updated"])
                record(request.user, "featured_removed", "Listing", previous.pk,
                       f"Replaced {previous.street_address} as the featured home.")
            listing.is_featured = True
            listing.last_modified_by = request.user
            listing.save(update_fields=["is_featured", "last_modified_by", "date_updated"])
            record(request.user, "featured_set", "Listing", listing.pk,
                   f"Selected {listing.street_address} as the featured home.")
            messages.success(request, f"{listing.street_address} is now the featured home.")
    return redirect("listings_admin:list")


@admin_required
@require_POST
def remove_featured(request, pk):
    """Remove the selected home through a protected POST and record the actor."""
    with transaction.atomic():
        listing = get_object_or_404(Listing.objects.select_for_update(), pk=pk)
        if listing.is_featured:
            listing.is_featured = False
            listing.last_modified_by = request.user
            listing.save(update_fields=["is_featured", "last_modified_by", "date_updated"])
            record(request.user, "featured_removed", "Listing", listing.pk,
                   f"Removed {listing.street_address} as the featured home.")
            messages.success(request, "The home is no longer featured.")
        else:
            messages.info(request, "This home is not featured.")
    return redirect("listings_admin:list")
