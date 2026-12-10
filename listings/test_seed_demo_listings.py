"""The seed_demo_listings command: four listings, four validated photos each, safe to repeat."""
import json
from io import BytesIO, StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

from django.contrib.auth.models import User
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase
from PIL import Image

from listings.management.commands.seed_demo_listings import DEFAULT_FOLDER
from listings.models import Listing, ListingPhoto
from listings.test_utils import IsolatedPhotoStorage


class SeedDemoListingsTests(IsolatedPhotoStorage, TestCase):
    def setUp(self):
        User.objects.create_superuser("carlos", "c@example.com", "pw")
        self.folder = TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.path = Path(self.folder.name)
        manifest = json.loads((DEFAULT_FOLDER / "manifest.json").read_text(encoding="utf-8"))
        (self.path / "manifest.json").write_text(json.dumps(manifest))
        self.files = [p["file"] for item in manifest["listings"] for p in item["photos"]]

    def make_photos(self, skip=None):
        for name in self.files:
            if name == skip:
                continue
            buffer = BytesIO()
            Image.new("RGB", (2400, 1600), "tan").save(buffer, "JPEG")
            (self.path / name).write_bytes(buffer.getvalue())

    def run_command(self):
        out = StringIO()
        call_command("seed_demo_listings", folder=str(self.path), stdout=out)
        return out.getvalue()

    def test_manifest_has_sixteen_photos_with_a_floor_plan_and_exteriors_per_listing(self):
        manifest = json.loads((DEFAULT_FOLDER / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(len(manifest["listings"]), 4)
        for item in manifest["listings"]:
            kinds = [p["kind"] for p in item["photos"]]
            self.assertEqual(kinds, ["exterior", "interior", "interior", "floor plan"])
            for p in item["photos"]:
                self.assertTrue(p["alt"] and p["credit"] and p["license"] and p["source"].startswith("https://"))
        self.assertEqual(len(set(self.files)), 16)

    def test_creates_four_listings_with_four_resized_photos_in_order(self):
        self.make_photos()
        self.run_command()
        self.assertEqual(Listing.objects.count(), 4)
        for listing in Listing.objects.all():
            slots = list(listing.photos.values_list("display_order", flat=True))
            self.assertEqual(slots, [1, 2, 3, 4])
            self.assertTrue(listing.photos.first().alternative_text)
        # Close Django's file wrapper too; Pillow does not own that handle.
        with ListingPhoto.objects.first().image_file.open("rb") as photo:
            with Image.open(photo) as img:
                self.assertLessEqual(max(img.size), 1600)

    def test_running_twice_does_not_duplicate(self):
        self.make_photos()
        self.run_command()
        self.assertIn("Added 0", self.run_command())
        self.assertEqual(Listing.objects.count(), 4)
        self.assertEqual(ListingPhoto.objects.count(), 16)

    def test_missing_photo_stops_before_anything_is_created(self):
        self.make_photos(skip=self.files[5])
        with self.assertRaises(CommandError):
            self.run_command()
        self.assertEqual(Listing.objects.count(), 0)

    def test_corrupt_photo_is_rejected_without_a_partial_listing(self):
        self.make_photos()
        (self.path / self.files[0]).write_bytes(b"not an image" * 500)
        with self.assertRaises(CommandError):
            self.run_command()
        self.assertEqual(Listing.objects.count(), 0)
