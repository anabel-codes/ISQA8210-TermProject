"""Demo plan replacement is explicit, repeatable and leaves genuine uploads alone."""
import json
from io import StringIO
from unittest.mock import patch

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase

from listings.models import Listing, ListingPhoto
from listings.test_seed_demo_listings import SeedDemoListingsTests
from listings.test_utils import IsolatedPhotoStorage


class ReplaceDemoPlansTests(IsolatedPhotoStorage, TestCase):
    def setUp(self):
        SeedDemoListingsTests.setUp(self)
        SeedDemoListingsTests.make_photos(self)
        SeedDemoListingsTests.run_command(self)
        self.photo = Listing.objects.get(street_address="7315 Hickory Lane").photos.get(display_order=4)
        self.photo.alternative_text = "Floor plan drawing of a single-level ranch home"
        self.photo.save()

    def replace(self, apply=False):
        """Exercise the command against isolated files and database fixtures."""
        output = StringIO()
        call_command("replace_demo_plans", folder=str(self.path), apply=apply, stdout=output)
        return output.getvalue()

    def test_preview_and_repeat_preserve_photo_count_order_and_other_slots(self):
        before = list(ListingPhoto.objects.values_list("pk", "image_file", "alternative_text"))
        self.assertIn("Preview: 1", self.replace())
        self.assertEqual(before, list(ListingPhoto.objects.values_list("pk", "image_file", "alternative_text")))
        self.assertIn("Replaced 1", self.replace(apply=True))
        self.photo.refresh_from_db()
        self.assertNotIn("plan", self.photo.alternative_text)
        self.assertEqual(ListingPhoto.objects.count(), 16)
        self.assertEqual(list(self.photo.listing.photos.values_list("display_order", flat=True)), [1, 2, 3, 4])
        for pk, name, alt in before:
            if pk != self.photo.pk:
                unchanged = ListingPhoto.objects.get(pk=pk)
                self.assertEqual((unchanged.image_file.name, unchanged.alternative_text), (name, alt))
        self.assertIn("Replaced 0", self.replace(apply=True))

    def test_invalid_replacement_keeps_original(self):
        manifest = json.loads((self.path / "manifest.json").read_text())
        (self.path / manifest["listings"][0]["photos"][3]["file"]).write_bytes(b"not a photo")
        old_name = self.photo.image_file.name
        with self.assertRaises(CommandError):
            self.replace(apply=True)
        self.photo.refresh_from_db()
        self.assertEqual(self.photo.image_file.name, old_name)

    def test_database_failure_removes_new_file_and_restores_record(self):
        old_name = self.photo.image_file.name
        with patch.object(ListingPhoto, "save", side_effect=RuntimeError("write failed")):
            with self.assertRaises(RuntimeError):
                self.replace(apply=True)
        self.photo.refresh_from_db()
        self.assertEqual(self.photo.image_file.name, old_name)
        self.assertTrue(self.photo.image_file.storage.exists(old_name))
        from pathlib import Path
        self.assertFalse(list(Path(self.photo.image_file.path).parent.glob("*interior-4*")))

    def test_replaces_previous_exterior_revision_with_an_interior(self):
        self.photo.alternative_text = "Front of a single-level ranch house with a landscaped lawn"
        self.photo.save()
        self.assertIn("Replaced 1", self.replace(apply=True))
        self.photo.refresh_from_db()
        self.assertIn("Dining room", self.photo.alternative_text)
