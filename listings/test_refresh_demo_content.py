"""Content refresh preserves unrelated copy and produces an attributable, repeatable update."""
from io import StringIO

from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase

from listings.demo_descriptions import demo_description
from listings.models import Listing
from reports.models import AuditLog
from siteprofile.demo_content import DEMO_BIOGRAPHY
from siteprofile.models import SiteProfile


class RefreshDemoContentTests(TestCase):
    def setUp(self):
        User.objects.create_user("carlos")
        call_command("seed_demo", stdout=StringIO())
        self.sample = Listing.objects.get(street_address="4812 Underwood Avenue")
        self.sample.description = "<p>This is sample text from the prototype.</p>"
        self.sample.save()
        call_command("seed_demo_site", stdout=StringIO())
        self.profile = SiteProfile.load()
        self.profile.biography = "<p>This is a course demonstration profile.</p>"
        self.profile.save()
        AuditLog.objects.all().delete()

    def test_preview_apply_and_repeat(self):
        call_command("refresh_demo_content", stdout=StringIO())
        self.sample.refresh_from_db()
        self.assertIn("sample text", self.sample.description)
        call_command("refresh_demo_content", apply=True, stdout=StringIO())
        self.sample.refresh_from_db()
        self.profile.refresh_from_db()
        self.assertEqual(self.sample.description, demo_description(self.sample.street_address))
        self.assertEqual(self.profile.biography, DEMO_BIOGRAPHY)
        self.assertEqual(AuditLog.objects.count(), 2)
        call_command("refresh_demo_content", apply=True, stdout=StringIO())
        self.assertEqual(AuditLog.objects.count(), 2)

    def test_preserves_administrator_copy(self):
        self.sample.description = "<p>The administrator's own description.</p>"
        self.sample.save()
        self.profile.biography = "<p>The broker's own biography.</p>"
        self.profile.save()
        call_command("refresh_demo_content", apply=True, stdout=StringIO())
        self.sample.refresh_from_db()
        self.profile.refresh_from_db()
        self.assertIn("administrator's own", self.sample.description)
        self.assertIn("broker's own", self.profile.biography)
        self.assertFalse(AuditLog.objects.exists())
