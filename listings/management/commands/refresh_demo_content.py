"""Refresh only recognized fictional content after backing up a testing database."""
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from listings.demo_descriptions import DESCRIPTIONS, demo_description
from listings.models import Listing
from reports.audit import record
from siteprofile.demo_content import DEMO_BIOGRAPHY
from siteprofile.models import SiteProfile


class Command(BaseCommand):
    help = "Preview reviewed demo descriptions/bio; back up the database before using --apply."

    def add_arguments(self, parser):
        """Preview by default so the selected sample records can be reviewed first."""
        parser.add_argument("--apply", action="store_true")

    def handle(self, *args, **options):
        """Update known demo copy atomically, preserving unrelated administrator content."""
        changes = []
        markers = ("sample text from the prototype", "sample listing for the sprint 3",
                   "fictional demonstration listing", "fictional millard listing")
        for listing in Listing.objects.filter(street_address__in=DESCRIPTIONS):
            old = listing.description
            revised = demo_description(listing.street_address)
            if old != revised and any(marker in old.casefold() for marker in markers):
                changes.append((listing, "description", revised, "Listing"))
        profile = SiteProfile.load()
        if (profile and profile.broker_name == "Carlos Kosala"
                and "course demonstration profile" in profile.biography.casefold()
                and profile.biography != DEMO_BIOGRAPHY):
            changes.append((profile, "biography", DEMO_BIOGRAPHY, "SiteProfile"))
        for instance, _, _, entity in changes:
            self.stdout.write(f"{entity} #{instance.pk}: reviewed demonstration copy")
        if not options["apply"]:
            self.stdout.write(f"Preview: {len(changes)} update(s). Back up the database, then use --apply.")
            return
        actor = User.objects.filter(username="carlos").first()
        if changes and actor is None:
            raise CommandError("Carlos's account is required to attribute the content update.")
        with transaction.atomic():
            for instance, field, revised, entity in changes:
                setattr(instance, field, revised)
                instance.save(update_fields=[field])
                record(actor, "updated", entity, instance.pk, "Updated reviewed demonstration wording.")
        self.stdout.write(self.style.SUCCESS(f"Updated {len(changes)} demonstration record(s)."))
