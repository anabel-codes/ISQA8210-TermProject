"""Values every public page needs: office contact details for the header drawer and footer."""

from django.conf import settings

from siteprofile.models import SiteProfile

OFFICE_HOURS = "Monday to Friday, 8 am to 4 pm"
PLACEHOLDER = {"email": "office@ckrealestate.example", "demo_email": True, "phone": "[Office phone]", "hours": OFFICE_HOURS}


def site(request):
    """Provide office contact details and the active-listing count used by management navigation."""
    extra = {}
    if request.path.startswith("/manage/") and request.user.is_authenticated:
        from .models import Listing

        extra["sb_count"] = Listing.objects.filter(is_active=True).count()
    return {"office": office_details(), **extra}


def office_details():
    """Office email, phone and hours: the Site Profile if saved, else OFFICE_EMAIL, else the example address."""
    profile = SiteProfile.load()
    office = dict(PLACEHOLDER)
    if profile:
        office.update(email=profile.email, phone=profile.phone, demo_email=profile.email.endswith(".example"))
    elif getattr(settings, "OFFICE_EMAIL", "") and "example" not in settings.OFFICE_EMAIL:
        office["email"] = settings.OFFICE_EMAIL
        office["demo_email"] = False
    return office
