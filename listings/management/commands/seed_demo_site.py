"""Prepare labeled sample office content without replacing existing team data."""
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from localarea.models import LocalAreaCategory, LocalAreaEntry
from reports.audit import record
from siteprofile.models import SiteProfile

RESOURCES = [
    ("Education", "Omaha Public Schools", "District information, enrollment resources and school calendars.", "https://www.ops.org/"),
    ("Community", "Omaha Public Library", "Library locations, opening hours, events and resources for residents.", "https://omahalibrary.org/"),
    ("Things to do", "Visit Omaha", "Visitor information, neighborhood guides, attractions and local events.", "https://www.visitomaha.com/"),
]


class Command(BaseCommand):
    help = "Create a sample broker profile and local resources on a development/testing site. Existing content is preserved."

    def handle(self, *args, **options):
        """Add missing demonstration content, attributing each created record to its administrator."""
        admin = User.objects.filter(username="carlos").first()
        if not admin:
            raise CommandError("Create Carlos's administrator account first.")
        with transaction.atomic():
            if not SiteProfile.objects.exists():
                profile = SiteProfile.objects.create(
                    broker_name="Carlos Kosala",
                    biography=("<p>Carlos Kosala is the broker at CK Real Estate. The office helps buyers explore "
                               "homes in Benson, Downtown, Happy Hollow and Rockbrook. Carlos and Janet keep "
                               "listing details up to date and answer questions about available properties.</p>"
                               "<p>This is a course demonstration profile. The office address and phone number "
                               "below are sample details; use the project email for demonstration inquiries.</p>"),
                    office_address="Demonstration office, Omaha, Nebraska",
                    phone="402-555-0146", email="ckestate.b@gmail.com",
                    website="https://ejvincent10.pythonanywhere.com/", editor=admin,
                )
                record(admin, "created", "SiteProfile", profile.pk, "Created the labeled demonstration broker profile.")
            for category, title, description, url in RESOURCES:
                group, _ = LocalAreaCategory.objects.get_or_create(name=category)
                entry, made = LocalAreaEntry.objects.get_or_create(
                    title=title, defaults={"category": group, "description": description, "web_link": url, "editor": admin},
                )
                if made:
                    record(admin, "created", "LocalAreaEntry", entry.pk, f"Added demonstration resource: {title}.")
        self.stdout.write(self.style.SUCCESS("Sample office content is ready; existing content was preserved."))
