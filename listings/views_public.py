"""Public pages. Every query uses Listing.active (is_active=True)."""

from decimal import Decimal
import json
from django.conf import settings

from django.db.models import Count, Q
from django.shortcuts import render

from inquiries.forms import InquiryForm
from reports.models import SearchLog

from .models import Listing, Neighborhood, PriceRange, PropertyType
from .neighborhood_photos import NEIGHBORHOOD_PHOTOS

BAND = Decimal("50000")
TYPE_ORDER = ["Ranch", "Tudor", "Split-Entry", "Townhome", "Condominium"]
HOOD_AREA = {
    "Benson": "North-central Omaha",
    "Downtown": "Central Omaha",
    "Happy Hollow": "Midtown Omaha",
    "Rockbrook": "West Omaha",
}


def ordered_types():
    """Home types in the order the case lists them; any type Carlos adds later goes last."""
    rank = {name: i for i, name in enumerate(TYPE_ORDER)}
    return sorted(PropertyType.objects.all(), key=lambda t: (rank.get(t.name, 99), t.name))


def _cards():
    """Load active listings with their lookup rows and photos, placing featured homes first."""
    return Listing.active.select_related(
        "property_type", "neighborhood", "current_status"
    ).prefetch_related("photos").order_by("-is_featured", "-date_created", "-pk")


def _search_options():
    """Return the neighborhood, property-type and price-band options for public search forms."""
    return {
        "hoods": Neighborhood.objects.all(),
        "types": ordered_types(),
        "bands": PriceRange.objects.all(),
    }


def home(request):
    """Handle GET / with featured and recent active listings and neighborhood listing counts."""
    from localarea.models import LocalAreaEntry

    local_entries = LocalAreaEntry.objects.filter(is_active=True).select_related("category").order_by("category__name", "title")[:3]
    listings = _cards()
    featured = listings.filter(is_featured=True).first()
    hoods = Neighborhood.objects.annotate(
        n=Count("listing", filter=Q(listing__is_active=True))
    ).order_by("name")
    for h in hoods:
        h.area = HOOD_AREA.get(h.name, "Omaha")
        h.photo = NEIGHBORHOOD_PHOTOS.get(h.name)
    # Reuse the prefetched cover photos of distinct active homes in the broker section.
    recent = list(listings[:12])
    about_photos = [listing.cover_photo for listing in recent if listing.cover_photo][:2]
    return render(request, "public/home.html", {
        "featured": featured, "local_entries": local_entries,
        "listings": recent, "about_photos": about_photos,
        "total": listings.count(),
        "hood_cards": hoods,
        **_search_options(),
    })


def active_listing(pk):
    """Return one public listing with its lookups and photos, or None when it is hidden or unknown."""
    return Listing.active.select_related(
        "property_type", "neighborhood", "current_status"
    ).prefetch_related("photos").filter(pk=pk).first()


def listing_detail(request, pk):
    """US-06 details page: address, price, status, description, features, type, neighborhood, photos.

    Deactivated or unknown listings show a friendly page with a 404 status (Listing.active only).
    """
    listing = active_listing(pk)
    if listing is None:
        return render(request, "public/listing_unavailable.html", status=404)
    return render(request, "public/listing_detail.html", {"l": listing, "inquiry_form": InquiryForm()})


def photo_credits(request):
    """Render the stock-photo credits without implying that those homes are active listings."""
    manifest = json.loads((settings.BASE_DIR / "seed/demo_photos/manifest.json").read_text(encoding="utf-8"))
    return render(request, "public/photo_credits.html", {
        "demo_photos": manifest["listings"], "neighborhood_photos": NEIGHBORHOOD_PHOTOS.items(),
    })


def listing_list(request):
    """US-05 browse page. The three filters (US-10 to US-12) are plain GET parameters.

    A submitted search is completed only after a filtered results page renders (D5).
    """
    listings = _cards()
    ptype = request.GET.get("type", "")
    hood = request.GET.get("hood", "")
    band = request.GET.get("band", "")
    chosen_band = None
    if ptype:
        listings = listings.filter(property_type__name=ptype)
    if hood:
        listings = listings.filter(neighborhood__name=hood)
    if band:
        chosen_band = PriceRange.objects.filter(pk=band).first() if band.isdigit() else None
        if chosen_band:
            # Lower bound included, upper excluded (D2).
            listings = listings.filter(
                price__gte=chosen_band.lower_value, price__lt=chosen_band.upper_value
            )
    response = render(request, "public/listing_list.html", {
        "listings": listings,
        "filters": {"type": ptype, "hood": hood, "band": band},
        "chosen_band": chosen_band,
        "filtered": bool(ptype or hood or chosen_band),
        **_search_options(),
    })
    if request.GET.get("search") == "1":
        selected_type = PropertyType.objects.filter(name=ptype).first() if ptype else None
        selected_hood = Neighborhood.objects.filter(name=hood).first() if hood else None
        if selected_type or selected_hood or chosen_band:
            SearchLog.objects.create(
                property_type=selected_type, neighborhood=selected_hood,
                price_range=chosen_band, is_completed=True,
            )
    return response
