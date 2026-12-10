"""US-16: send a visitor's inquiry about one listing to the office by email."""

import logging

from django.conf import settings
from django.contrib import messages
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from accounts.mixins import admin_required
from reports.audit import record
from django.core.mail import EmailMessage
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_GET, require_POST

from listings.context_processors import office_details
from listings.views_public import active_listing
from siteprofile.views import broker_profile

from .forms import InquiryForm, RecoveryFilterForm
from .models import FailedInquiry

logger = logging.getLogger("inquiries")


def within_submission_limit(request, form):
    """Allow five valid attempts per browser session in ten minutes, across both forms."""
    now = timezone.now().timestamp()
    recent = [stamp for stamp in request.session.get("inquiry_attempts", []) if stamp > now - 600]
    if len(recent) >= 5:
        form.add_error(None, "Please wait ten minutes before sending another message.")
        return False
    request.session["inquiry_attempts"] = [*recent, now]
    return True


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
        f"From: {data['name']}\nEmail: {data['email']}\n\nMessage:\n{data['message']}\n"
    )
    sent = EmailMessage(
        subject=subject.replace("\n", " "),
        body=body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[office_details()["email"]],
        reply_to=[data["email"]],
    ).send(fail_silently=False)
    if sent != 1:
        raise RuntimeError("The email backend did not accept the inquiry.")


def deliver(form, listing=None, listing_url=""):
    """Send an inquiry; retain its contents privately if delivery fails."""
    try:
        send_inquiry(form.cleaned_data, listing, listing_url)
    except Exception:
        inquiry = FailedInquiry.objects.create(
            **form.cleaned_data, listing=listing, listing_url=listing_url,
        )
        # Do not put visitor names, addresses or message contents in server logs.
        logger.error("Inquiry email failed; saved recovery record %s.", inquiry.pk)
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
    if form.is_valid() and within_submission_limit(request, form):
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
    if form.is_valid() and within_submission_limit(request, form):
        if deliver(form):
            return redirect(f"{reverse('public:about')}?inquiry=sent#write")
        failed = True
    return broker_profile(request, {"inquiry_form": form, "inquiry_failed": failed})


@admin_required
@require_GET
def failed_inquiries(request):
    """Show retained inquiries only to administrators, with bounded pagination."""
    rows = FailedInquiry.objects.select_related("listing", "resent_by")
    form = RecoveryFilterForm(request.GET)
    if form.is_valid():
        data = form.cleaned_data
        if data["status"]:
            rows = rows.filter(sent_at__isnull=data["status"] == "pending")
        if data["q"]:
            term = data["q"]
            rows = rows.filter(Q(name__icontains=term) | Q(email__icontains=term)
                               | Q(message__icontains=term) | Q(listing__street_address__icontains=term))
        # Keep order stable across pages; never accept a raw query-string column.
        rows = rows.order_by(*{"oldest": ("created_at", "pk"), "name": ("name", "-created_at", "-pk")}
                             .get(data["order"], ("-created_at", "-pk")))
    else:
        rows = rows.none()
    keep = request.GET.copy()
    keep.pop("page", None)
    return render(request, "manage/failed_inquiries.html", {
        "nav": "inquiries", "page": Paginator(rows, form.cleaned_data.get("per", 20) or 20).get_page(request.GET.get("page")),
        "form": form, "keep": keep.urlencode(),
    })


@admin_required
@require_GET
def inquiry_detail(request, pk):
    """Let administrators read one retained message without triggering email delivery."""
    inquiry = get_object_or_404(FailedInquiry.objects.select_related("listing", "resent_by"), pk=pk)
    return render(request, "manage/inquiry_detail.html", {"nav": "inquiries", "inquiry": inquiry})


@admin_required
@require_POST
def retry_inquiry(request, pk):
    """Resend one pending inquiry once; keep its recovery record and audit receipt."""
    with transaction.atomic():
        inquiry = get_object_or_404(FailedInquiry.objects.select_for_update().select_related("listing"), pk=pk)
        if inquiry.sent_at:
            messages.info(request, "This inquiry has already been resent.")
        else:
            try:
                send_inquiry({"name": inquiry.name, "email": inquiry.email, "message": inquiry.message},
                             inquiry.listing, inquiry.listing_url)
            except Exception:
                logger.error("Inquiry retry failed for recovery record %s.", inquiry.pk)
                messages.error(request, "Email is still unavailable. The inquiry is kept here for recovery.")
            else:
                inquiry.sent_at = timezone.now()
                inquiry.resent_by = request.user
                inquiry.save(update_fields=["sent_at", "resent_by"])
                record(request.user, "inquiry_resent", "FailedInquiry", inquiry.pk,
                       "Resent a retained inquiry to the office.")
                messages.success(request, "Inquiry resent to the office.")
    if request.POST.get("return_to") == "detail":
        return redirect("inquiries:detail", pk=pk)
    return redirect("inquiries:failed")
