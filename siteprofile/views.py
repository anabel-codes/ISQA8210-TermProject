"""Broker profile: the public /about/ page and the /manage/profile/ edit form (US-17)."""

import re

from django.contrib import messages
from django.db import transaction
from django.shortcuts import redirect, render

from accounts.mixins import admin_required
from inquiries.forms import InquiryForm
from reports.audit import record

from .forms import SiteProfileForm, clean_biography_html
from .models import SiteProfile

# Shown in [brackets] until Carlos or Janet fills in the profile (BLUEPRINT US-17).
PLACEHOLDER = {
    "broker_name": "Carlos Kosala",
    "biography": "[Carlos's own bio goes here: how long he has sold homes in Omaha, which neighborhoods he knows best, and how he likes to work with buyers and sellers.]",
    "office_address": "[Office address], Omaha, NE",
    "phone": "[Office phone]",
    "email": "[Office email]",
    "website": "[Website]",
}


def broker_profile(request, extra=None):
    """Handle GET /about/: the broker's bio, portrait, address, phone, website and email.

    extra lets the US-18 contact form show its errors on this same page.
    """
    extra = {"inquiry_form": InquiryForm(), **(extra or {})}
    profile = SiteProfile.load()
    if profile is None:
        return render(request, "public/about.html", {"profile": None, "contact": PLACEHOLDER, **extra})
    contact = {
        "broker_name": profile.broker_name,
        "office_address": profile.office_address,
        "phone": profile.phone,
        "email": profile.email,
        "website": profile.website,
    }
    return render(request, "public/about.html", {
        "profile": profile,
        "contact": contact,
        "bio_html": clean_biography_html(profile.biography),
        "phone_href": re.sub(r"[^\d+]", "", profile.phone),
        **extra,
    })


@admin_required
def profile_edit(request):
    """Show the profile form on GET; validate POST and atomically save the one profile row and its audit entry."""
    profile = SiteProfile.load()
    # Read these before the form touches the instance: a failed save must still show the stored portrait.
    old_portrait = profile.portrait_image_file.name if profile and profile.portrait_image_file else ""
    portrait_url = profile.portrait_image_file.url if old_portrait else ""
    posting = request.method == "POST"  # an empty POST is still a submission, so do not test request.POST itself
    form = SiteProfileForm(request.POST if posting else None, request.FILES if posting else None, instance=profile)
    if posting and form.is_valid():
        saved = form.save(commit=False)
        saved.editor = request.user
        changed = [str(form[name].label).lower() for name in form.changed_data]
        with transaction.atomic():
            saved.save()
            if profile is None:
                summary = "Created the broker profile"
            elif changed:
                summary = "Updated the broker profile: " + ", ".join(changed)
            else:
                summary = "Saved the broker profile with no changes"
            record(request.user, "created" if profile is None else "updated", "SiteProfile", saved.pk, summary)
        new_portrait = saved.portrait_image_file.name if saved.portrait_image_file else ""
        if old_portrait and old_portrait != new_portrait:
            saved.portrait_image_file.storage.delete(old_portrait)  # the host has a small disk quota
        messages.success(request, "Profile saved. The About page shows it now.")
        return redirect("listings_admin:profile")
    if posting and form.errors:
        messages.error(request, "The profile was not saved. Check the marked fields and try again.")
    return render(request, "manage/profile_form.html", {
        "form": form,
        "profile": profile,
        "portrait_url": portrait_url,
        "nav": "profile",
    })
