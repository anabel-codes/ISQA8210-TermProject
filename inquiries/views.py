"""US-16: send a visitor's inquiry about one listing to the office by email."""

import logging

from django.conf import settings
from django.core.mail import EmailMessage
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from listings.context_processors import office_details
from listings.views_public import active_listing
from siteprofile.views import broker_profile

from .forms import InquiryForm

logger = logging.getLogger("inquiries")


def send_inquiry(data, listing=None, listing_url=""):
    """Email one inquiry to the office. The visitor's address is the Reply-To, so the office can just reply.

    listing is None for the general contact form (US-18), which reuses this function.
    """
    if listing:
        where = f"{listing.street_address}, {listing.city}, {listing.state} {listing.zip_code}"
        subject = f"Website inquiry: {listing.street_address}"
        about = f"Listing: {where} (listing {listing.pk})\nLink: {listing_url}\n"
    else:
        subject = "Website message from the broker profile page"
        about = "Sent from the broker profile page.\n"
    body = (
        f"New message from the CK Real Estate website.\n\n{about}"
        f"From: {data['name']} <{data['email']}>\n\nMessage:\n{data['message']}\n"
    )
    EmailMessage(
        subject=subject.replace("\n", " "),
        body=body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[office_details()["email"]],
        reply_to=[data["email"]],
    ).send(fail_silently=False)


def deliver(form, listing=None, listing_url=""):
    """Email a valid form to the office. Return False, after logging the whole inquiry, if sending fails.

    Paul confirmed inquiries are never stored, so the server log is the only copy when email is down.
    """
    try:
        send_inquiry(form.cleaned_data, listing, listing_url)
    except Exception:
        logger.exception(
            "Inquiry email failed. Listing %s. From %s <%s>. Message: %s",
            listing.pk if listing else "none", form.cleaned_data["name"],
            form.cleaned_data["email"], form.cleaned_data["message"],
        )
        return False
    return True


@require_POST
def listing_inquiry(request, pk):
    """US-16. Invalid input shows the errors again; a sending failure is logged and explained."""
    listing = active_listing(pk)
    if listing is None:
        return render(request, "public/listing_unavailable.html", status=404)
    form = InquiryForm(request.POST)
    failed = False
    if form.is_valid():
        url = request.build_absolute_uri(reverse("public:listing_detail", args=[listing.pk]))
        if deliver(form, listing, url):
            return redirect(f"{reverse('public:listing_detail', args=[listing.pk])}?inquiry=sent#contact")
        failed = True
    return render(request, "public/listing_detail.html", {
        "l": listing, "inquiry_form": form, "inquiry_failed": failed,
    })


@require_POST
def general_inquiry(request):
    """US-18: the same form on the broker profile page, with no listing."""
    form = InquiryForm(request.POST)
    failed = False
    if form.is_valid():
        if deliver(form):
            return redirect(f"{reverse('public:about')}?inquiry=sent#write")
        failed = True
    return broker_profile(request, {"inquiry_form": form, "inquiry_failed": failed})
