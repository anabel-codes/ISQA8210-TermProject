"""Install the owner-approved fictional portrait without replacing an existing photo."""
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from reports.audit import record
from siteprofile.forms import SiteProfileForm
from siteprofile.models import SiteProfile

NOTICE = "AI-edited demo portrait of the fictional broker, based on an owner-supplied photograph."


class Command(BaseCommand):
    help = "Preview installing Carlos's approved demo portrait; back up database/media before --apply."

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true")

    def handle(self, *args, **options):
        """Use the normal image validator, preserve other profile fields and record the change."""
        profile = SiteProfile.load()
        if not profile or profile.broker_name != "Carlos Kosala":
            raise CommandError("Carlos's demonstration profile must already exist.")
        if profile.portrait_image_file:
            if NOTICE in profile.biography:
                self.stdout.write("The approved demonstration portrait is already installed.")
                return
            raise CommandError("An existing portrait is present; use the profile editor to review it.")
        actor = get_user_model().objects.filter(username="carlos").first()
        if not actor:
            raise CommandError("Carlos's administrator account must already exist.")
        data = {name: getattr(profile, name) for name in (
            "broker_name", "biography", "office_address", "phone", "website", "email",
        )}
        if NOTICE not in data["biography"]:
            data["biography"] += f"<p><small><em>{NOTICE}</em></small></p>"
        source = Path(settings.BASE_DIR) / "seed/profile/carlos-demo-portrait.png"
        form = SiteProfileForm(data, {"portrait_image_file": SimpleUploadedFile(
            "carlos-demo-portrait.png", source.read_bytes(), content_type="image/png",
        )}, instance=profile)
        if not form.is_valid():
            raise CommandError(str(form.errors))
        if not options["apply"]:
            self.stdout.write("Preview: install the approved portrait and AI disclosure. Use --apply after backup.")
            return
        saved = form.save(commit=False)
        saved.editor = actor
        try:
            with transaction.atomic():
                saved.save()
                record(actor, "updated", "SiteProfile", saved.pk, "Added the approved AI-edited demonstration portrait.")
        except Exception:
            if saved.portrait_image_file and saved.portrait_image_file._committed:
                saved.portrait_image_file.storage.delete(saved.portrait_image_file.name)
            raise
        self.stdout.write(self.style.SUCCESS("Approved demonstration portrait installed; other profile details preserved."))
