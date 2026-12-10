from io import StringIO
from pathlib import Path
from unittest.mock import patch

from django.conf import settings
from django.core.management import call_command, CommandError
from django.test import TestCase
from django.urls import reverse

from reports.models import AuditLog
from .management.commands.install_demo_portrait import NOTICE
from .tests import MediaMixin, ProfileDataMixin


class DemoPortraitTests(MediaMixin, ProfileDataMixin, TestCase):
    def test_preview_apply_and_repeat_preserve_contact_details(self):
        profile = self.make_profile()
        before = (profile.email, profile.office_address, profile.phone)
        call_command("install_demo_portrait", stdout=StringIO())
        profile.refresh_from_db()
        self.assertFalse(profile.portrait_image_file)
        call_command("install_demo_portrait", apply=True, stdout=StringIO())
        profile.refresh_from_db()
        self.assertTrue(Path(profile.portrait_image_file.path).exists())
        self.assertEqual((profile.email, profile.office_address, profile.phone), before)
        self.assertIn(NOTICE, profile.biography)
        self.assertContains(self.client.get(reverse("public:about")), "AI-edited demo portrait")
        call_command("install_demo_portrait", apply=True, stdout=StringIO())
        self.assertEqual(AuditLog.objects.filter(entity_name="SiteProfile").count(), 1)

    def test_existing_portrait_is_preserved(self):
        self.make_profile(portrait_image_file="profile/real-portrait.jpg")
        with self.assertRaisesMessage(CommandError, "existing portrait"):
            call_command("install_demo_portrait", apply=True, stdout=StringIO())

    def test_audit_failure_rolls_back_profile_and_cleans_new_file(self):
        profile = self.make_profile()
        with patch("siteprofile.management.commands.install_demo_portrait.record", side_effect=RuntimeError("audit")):
            with self.assertRaises(RuntimeError):
                call_command("install_demo_portrait", apply=True, stdout=StringIO())
        profile.refresh_from_db()
        self.assertFalse(profile.portrait_image_file)
        self.assertNotIn(NOTICE, profile.biography)
        self.assertEqual(list(Path(settings.MEDIA_ROOT).rglob("*.jpg")), [])
