"""US-04: four photos per listing, added with the listing or replaced later."""

import shutil
import tempfile
from io import BytesIO, StringIO
from pathlib import Path
from unittest.mock import patch

from django.contrib.auth.models import Group, User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from reports.models import AuditLog

from .models import Listing, ListingPhoto, ListingStatus, Neighborhood, PropertyType

MEDIA = tempfile.mkdtemp(prefix="ck-photos-")


def picture(name="p.jpg", fmt="JPEG", size=(2400, 1200), mode="RGB", color="steelblue"):
    buffer = BytesIO()
    Image.new(mode, size, color).save(buffer, fmt)
    content_type = "image/png" if fmt == "PNG" else "image/jpeg"
    return SimpleUploadedFile(name, buffer.getvalue(), content_type=content_type)


def four(prefix=""):
    data = {}
    for n in range(1, 5):
        data[f"photo_{n}"] = picture(f"{prefix}{n}.jpg")
        data[f"alt_{n}"] = f"{prefix}View {n}"
    return data


@override_settings(MEDIA_ROOT=MEDIA)
class ListingPhotoTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_lookups", stdout=StringIO())
        cls.admin = User.objects.create_user("editor")
        cls.admin.groups.add(Group.objects.create(name="Administrators"))
        cls.listing = Listing.objects.create(
            street_address="4812 Underwood Avenue", city="Omaha", zip_code="68132", price=399999,
            bedrooms=3, bathrooms=2, square_feet=1600,
            property_type=PropertyType.objects.first(), neighborhood=Neighborhood.objects.first(),
            administrator=cls.admin, last_modified_by=cls.admin,
            current_status=ListingStatus.objects.get(name=ListingStatus.AVAILABLE),
            description="Original description", features=["Fireplace"],
        )
        cls.url = reverse("listings_admin:photos", args=[cls.listing.pk])

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA, ignore_errors=True)

    def setUp(self):
        self.client.force_login(self.admin)

    def test_page_needs_an_administrator_login(self):
        self.client.logout()
        self.assertEqual(self.client.get(self.url).status_code, 302)
        self.assertEqual(self.client.post(self.url, four()).status_code, 302)
        self.assertEqual(ListingPhoto.objects.count(), 0)

    def test_four_photos_are_saved_in_order_resized_with_descriptions(self):
        response = self.client.post(self.url, four())
        self.assertRedirects(response, reverse("listings_admin:list"))
        saved = list(self.listing.photos.order_by("display_order"))
        self.assertEqual([p.display_order for p in saved], [1, 2, 3, 4])
        self.assertEqual([p.alternative_text for p in saved], [f"View {n}" for n in range(1, 5)])
        with Image.open(saved[0].image_file.path) as img:
            self.assertEqual(img.format, "JPEG")
            self.assertEqual(max(img.size), 1600)
        self.assertTrue(AuditLog.objects.filter(action="photos_saved", entity_id=self.listing.pk).exists())

    def test_png_is_accepted(self):
        data = four()
        data["photo_2"] = picture("two.png", fmt="PNG", mode="RGBA", size=(800, 600))
        self.assertEqual(self.client.post(self.url, data).status_code, 302)
        self.assertEqual(self.listing.photos.count(), 4)

    def test_fewer_than_four_is_refused_and_says_what_to_fix(self):
        data = four()
        del data["photo_4"]
        response = self.client.post(self.url, data)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Choose a JPEG or PNG for photo 4")
        self.assertEqual(ListingPhoto.objects.count(), 0)

    def test_unsupported_type_is_refused(self):
        data = four()
        data["photo_3"] = SimpleUploadedFile("notes.pdf", b"%PDF-1.4 not a picture", content_type="application/pdf")
        response = self.client.post(self.url, data)
        self.assertContains(response, "Photo 3 must be a JPEG or PNG")
        self.assertEqual(ListingPhoto.objects.count(), 0)

    def test_gif_is_not_accepted(self):
        data = four()
        data["photo_1"] = picture("one.gif", fmt="GIF", size=(50, 50))
        self.assertContains(self.client.post(self.url, data), "Photo 1 must be a JPEG or PNG")

    def test_file_over_5_mb_is_refused(self):
        data = four()
        data["photo_2"] = SimpleUploadedFile("big.jpg", b"\xff\xd8" + b"0" * (5 * 1024 * 1024), content_type="image/jpeg")
        self.assertContains(self.client.post(self.url, data), "Photo 2 is larger than 5 MB")
        self.assertEqual(ListingPhoto.objects.count(), 0)

    def test_every_photo_needs_a_description(self):
        data = four()
        data["alt_1"] = "   "
        self.assertContains(self.client.post(self.url, data), "Describe photo 1")
        self.assertEqual(ListingPhoto.objects.count(), 0)

    def test_replacing_swaps_all_four_and_keeps_one_set(self):
        self.client.post(self.url, four("old"))
        first = [p.image_file.path for p in self.listing.photos.all()]
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(self.url, four("new"))
        self.assertEqual(self.listing.photos.count(), 4)
        self.assertEqual(self.listing.photos.get(display_order=1).alternative_text, "newView 1")
        import os
        self.assertFalse(any(os.path.exists(path) for path in first))

    def test_one_replacement_keeps_the_other_three_files_and_captions(self):
        self.client.post(self.url, four("old"))
        before = {p.display_order: p for p in self.listing.photos.all()}
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(self.url, {
                "photo_2": picture("replacement.jpg", size=(400, 300)),
                "alt_2": "Updated living room",
            })
        self.assertRedirects(response, reverse("listings_admin:list"))
        after = {p.display_order: p for p in self.listing.photos.all()}
        self.assertEqual(set(after), {1, 2, 3, 4})
        self.assertEqual(after[2].alternative_text, "Updated living room")
        self.assertFalse(Path(before[2].image_file.path).exists())
        for slot in (1, 3, 4):
            self.assertEqual(after[slot].pk, before[slot].pk)
            self.assertEqual(after[slot].image_file.name, before[slot].image_file.name)
            self.assertEqual(after[slot].alternative_text, before[slot].alternative_text)
            self.assertTrue(Path(after[slot].image_file.path).is_file())
        self.assertContains(self.client.get(reverse("public:listing_detail", args=[self.listing.pk])), "Updated living room")
        self.assertTrue(AuditLog.objects.filter(entity_id=self.listing.pk, change_summary__contains="slots 2 ").exists())

    def test_existing_slots_can_be_kept_when_filling_missing_photos(self):
        first = ListingPhoto.objects.create(
            listing=self.listing, display_order=1, image_file="kept.jpg", alternative_text="Existing cover",
        )
        editor = self.client.get(self.url)
        self.assertContains(editor, 'name="photo_1" type="file" accept="image/jpeg,image/png" data-optional-replacement')
        self.assertContains(editor, 'name="photo_4" type="file" accept="image/jpeg,image/png" required')
        data = four("new")
        del data["photo_1"]
        missing_one = {key: value for key, value in four().items() if key not in {"photo_1", "photo_4"}}
        response = self.client.post(self.url, missing_one)
        self.assertContains(response, "Choose a JPEG or PNG for photo 4")
        self.assertEqual(self.listing.photos.count(), 1)
        self.assertRedirects(self.client.post(self.url, data), reverse("listings_admin:list"))
        self.assertEqual(self.listing.photos.count(), 4)
        self.assertEqual(self.listing.photos.get(display_order=1).pk, first.pk)

    def test_replacing_a_file_with_a_blank_description_keeps_the_saved_description(self):
        self.client.post(self.url, four("old"))
        before = self.listing.photos.get(display_order=2)
        response = self.client.post(self.url, {
            "photo_2": picture(size=(400, 300)), "alt_2": "  ",
        })
        self.assertRedirects(response, reverse("listings_admin:list"))
        after = self.listing.photos.get(display_order=2)
        self.assertNotEqual(after.image_file.name, before.image_file.name)
        self.assertEqual(after.alternative_text, before.alternative_text)
        self.assertEqual(self.listing.photos.count(), 4)

    def test_replacement_requires_a_description_if_none_is_saved(self):
        self.client.post(self.url, four("old"))
        self.listing.photos.filter(display_order=2).update(alternative_text="")
        before = self.listing.photos.get(display_order=2)
        response = self.client.post(self.url, {"photo_2": picture(size=(400, 300))})
        self.assertContains(response, "Describe photo 2")
        self.assertEqual(self.listing.photos.get(display_order=2).image_file.name, before.image_file.name)

    def test_truncated_jpeg_is_a_field_error_and_keeps_existing_files(self):
        self.client.post(self.url, four("old"))
        old_names = list(self.listing.photos.values_list("image_file", flat=True))
        old_files = set(p for p in Path(MEDIA).rglob("*") if p.is_file())
        data = four("new")
        data["photo_2"] = SimpleUploadedFile("broken.jpg", picture(size=(200, 200)).read()[:-2], "image/jpeg")
        response = self.client.post(self.url, data)
        self.assertContains(response, "Photo 2 must be a JPEG or PNG")
        self.assertEqual(list(self.listing.photos.values_list("image_file", flat=True)), old_names)
        self.assertEqual(set(p for p in Path(MEDIA).rglob("*") if p.is_file()), old_files)

    def test_storage_failure_removes_new_files_and_preserves_existing_set(self):
        self.client.post(self.url, four("old"))
        old_names = list(self.listing.photos.values_list("image_file", flat=True))
        old_files = set(p for p in Path(MEDIA).rglob("*") if p.is_file())
        storage = ListingPhoto._meta.get_field("image_file").storage
        original_save = storage.save
        calls = 0
        def fail_second_save(*args, **kwargs):
            nonlocal calls
            calls += 1
            if calls == 2:
                raise OSError("Storage unavailable")
            return original_save(*args, **kwargs)
        with patch.object(storage, "save", side_effect=fail_second_save):
            with self.assertRaises(OSError):
                self.client.post(self.url, four("new"))
        self.assertEqual(list(self.listing.photos.values_list("image_file", flat=True)), old_names)
        self.assertEqual(set(p for p in Path(MEDIA).rglob("*") if p.is_file()), old_files)

    def test_audit_failure_after_writing_photos_also_cleans_up_files(self):
        self.client.post(self.url, four("old"))
        old_names = list(self.listing.photos.values_list("image_file", flat=True))
        old_files = set(p for p in Path(MEDIA).rglob("*") if p.is_file())
        with patch("listings.views_admin.record", side_effect=RuntimeError("Audit failed")):
            with self.assertRaises(RuntimeError):
                self.client.post(self.url, four("new"))
        self.assertEqual(list(self.listing.photos.values_list("image_file", flat=True)), old_names)
        self.assertEqual(set(p for p in Path(MEDIA).rglob("*") if p.is_file()), old_files)

    def test_add_listing_page_has_photo_inputs_and_multipart(self):
        response = self.client.get(reverse("listings_admin:create"))
        self.assertContains(response, 'enctype="multipart/form-data"')
        for n in range(1, 5):
            self.assertContains(response, f'name="photo_{n}"')

    def test_listing_page_links_to_the_photos_page(self):
        self.assertContains(self.client.get(reverse("listings_admin:list")), self.url)

    def test_photos_show_on_the_public_listing_page(self):
        self.client.post(self.url, four())
        response = self.client.get(reverse("public:listing_detail", args=[self.listing.pk]))
        self.assertContains(response, "View 1")
        self.assertNotContains(response, "Property photos pending")


@override_settings(MEDIA_ROOT=MEDIA)
class AddListingWithPhotosTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA, ignore_errors=True)

    @classmethod
    def setUpTestData(cls):
        call_command("seed_lookups", stdout=StringIO())
        cls.admin = User.objects.create_user("editor")
        cls.admin.groups.add(Group.objects.create(name="Administrators"))

    def setUp(self):
        self.client.force_login(self.admin)

    def listing_data(self):
        return {
            "street_address": "100 Test Street", "city": "Omaha", "zip_code": "68132",
            "neighborhood": Neighborhood.objects.first().pk, "property_type": PropertyType.objects.first().pk,
            "bedrooms": 3, "bathrooms": 2, "square_feet": 1500, "price": "350,000",
            "features": "Fireplace; Fenced backyard",
            "description": "A bright three bedroom house close to parks, shops and schools in Omaha.",
        }

    def test_listing_with_four_photos_saves_both(self):
        response = self.client.post(reverse("listings_admin:create"), {**self.listing_data(), **four()})
        self.assertRedirects(response, reverse("listings_admin:list"))
        self.assertEqual(Listing.objects.get().photos.count(), 4)

    def test_listing_without_photos_is_not_published(self):
        response = self.client.post(reverse("listings_admin:create"), self.listing_data())
        self.assertContains(response, "All four photos are needed")
        self.assertEqual(Listing.objects.count(), 0)
        self.assertEqual(ListingPhoto.objects.count(), 0)

    def test_partial_photo_set_blocks_the_listing(self):
        data = {**self.listing_data(), **four()}
        del data["photo_4"]
        response = self.client.post(reverse("listings_admin:create"), data)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Choose a JPEG or PNG for photo 4")
        self.assertEqual(Listing.objects.count(), 0)
