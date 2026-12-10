"""Sample office content must be repeatable and preserve administrator edits."""
from io import StringIO
from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase
from localarea.models import LocalAreaEntry
from siteprofile.models import SiteProfile


class DemoSiteTests(TestCase):
    def test_seed_is_repeatable_and_preserves_edited_content(self):
        User.objects.create_user("carlos")
        call_command("seed_demo_site", stdout=StringIO())
        SiteProfile.objects.update(biography="Administrator's own biography")
        call_command("seed_demo_site", stdout=StringIO())
        self.assertEqual(SiteProfile.objects.count(), 1)
        self.assertEqual(SiteProfile.load().biography, "Administrator's own biography")
        self.assertEqual(LocalAreaEntry.objects.count(), 3)
