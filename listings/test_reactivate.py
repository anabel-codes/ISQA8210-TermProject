from datetime import date
from io import StringIO
from unittest.mock import patch

from django.contrib.auth.models import Group, User
from django.core.management import call_command
from django.test import Client, TestCase
from django.urls import reverse

from reports.audit import record
from reports.models import AuditLog

from .models import Listing, ListingPhoto, ListingStatus, Neighborhood, PropertyType


class ListingReactivateTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_lookups", stdout=StringIO())
        cls.owner = User.objects.create_user("owner")
        cls.admin = User.objects.create_user("editor")
        cls.admin.groups.add(Group.objects.create(name="Administrators"))
        fields = dict(
            zip_code="68132", price=400000, bedrooms=3, bathrooms=2, square_feet=1600,
            property_type=PropertyType.objects.first(), neighborhood=Neighborhood.objects.first(),
            administrator=cls.owner, last_modified_by=cls.owner,
            current_status=ListingStatus.objects.get(name=ListingStatus.SOLD),
            date_sold=date(2026, 1, 1), is_active=False,
            description="Original home description", features=["Fireplace"],
        )
        cls.listing = Listing.objects.create(street_address="4812 Underwood Avenue", **fields)
        cls.other = Listing.objects.create(street_address="123 Other Street", **fields)
        cls.photo = ListingPhoto.objects.create(
            listing=cls.listing, image_file="listings/kept.jpg", display_order=1,
            alternative_text="Front of home",
        )
        cls.history = record(cls.owner, "hidden", "Listing", cls.listing.pk, "Original hide event")
        cls.url = reverse("listings_admin:reactivate", args=[cls.listing.pk])

    def setUp(self):
        self.client.force_login(self.admin)

    def assert_still_hidden(self):
        self.listing.refresh_from_db()
        self.assertFalse(self.listing.is_active)
        self.assertEqual(self.listing.current_status.name, ListingStatus.SOLD)
        self.assertEqual(self.listing.date_sold, date(2026, 1, 1))
        self.assertEqual(self.listing.last_modified_by, self.owner)
        self.assertFalse(AuditLog.objects.filter(action="reactivated").exists())

    def test_restore_same_listing_preserves_details_photos_and_history(self):
        original = Listing.objects.values().get(pk=self.listing.pk)
        photo = ListingPhoto.objects.values().get(pk=self.photo.pk)
        history = AuditLog.objects.values().get(pk=self.history.pk)
        self.assertContains(self.client.get(reverse("listings_admin:list") + "?tab=hidden"), self.url)
        self.assertRedirects(self.client.post(self.url), reverse("listings_admin:list"))
        self.listing.refresh_from_db()
        self.assertTrue(self.listing.is_active)
        self.assertEqual(self.listing.current_status.name, ListingStatus.AVAILABLE)
        self.assertIsNone(self.listing.date_sold)
        self.assertEqual(self.listing.last_modified_by, self.admin)
        changed = {"is_active", "current_status_id", "date_sold", "last_modified_by_id", "date_updated"}
        restored = Listing.objects.values().get(pk=self.listing.pk)
        for field in original.keys() - changed:
            self.assertEqual(restored[field], original[field], field)
        self.assertEqual(ListingPhoto.objects.values().get(pk=self.photo.pk), photo)
        self.assertEqual(AuditLog.objects.values().get(pk=self.history.pk), history)
        self.other.refresh_from_db()
        self.assertFalse(self.other.is_active)
        entry = AuditLog.objects.get(action="reactivated", entity_id=self.listing.pk)
        self.assertEqual(entry.administrator, self.admin)
        self.assertEqual(entry.entity_name, "Listing")
        self.assertIn("Sold → Available", entry.change_summary)
        self.assertIn("2026-01-01", entry.change_summary)
        for name in ("public:listing_list", "public:home", "listings_admin:list"):
            self.assertContains(self.client.get(reverse(name)), self.listing.street_address)
        self.assertNotContains(self.client.get(reverse("listings_admin:list") + "?tab=hidden"), self.listing.street_address)
        self.assertEqual(self.client.post(self.url).status_code, 404)
        self.assertEqual(AuditLog.objects.filter(action="reactivated").count(), 1)

    def test_confirmation_and_cancel_do_not_change_listing(self):
        response = self.client.get(self.url)
        self.assertContains(response, "Show this listing on the public site again?")
        self.assertContains(response, 'name="csrfmiddlewaretoken"')
        self.assertContains(response, f'href="{reverse("listings_admin:list")}?tab=hidden">Cancel</a>')
        self.client.get(reverse("listings_admin:list") + "?tab=hidden")
        self.assert_still_hidden()

    def test_admin_access_csrf_and_methods(self):
        self.client.logout()
        for method in (self.client.get, self.client.post):
            self.assertEqual(method(self.url).status_code, 302)
        self.client.force_login(self.owner)
        for method in (self.client.get, self.client.post):
            self.assertEqual(method(self.url).status_code, 403)
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.admin)
        self.assertEqual(client.post(self.url).status_code, 403)
        self.client.force_login(self.admin)
        self.assertEqual(self.client.delete(self.url).status_code, 405)
        self.assert_still_hidden()

    def test_active_and_missing_listings_rejected(self):
        Listing.objects.filter(pk=self.listing.pk).update(is_active=True)
        for url in (self.url, reverse("listings_admin:reactivate", args=[999999])):
            for method in (self.client.get, self.client.post):
                self.assertEqual(method(url).status_code, 404)
        self.assertNotContains(self.client.get(reverse("listings_admin:list")), self.url)
        self.assertFalse(AuditLog.objects.filter(action="reactivated").exists())

    def test_audit_failure_rolls_back_restore(self):
        with patch("listings.views_admin.record", side_effect=RuntimeError("Audit failed")):
            with self.assertRaises(RuntimeError):
                self.client.post(self.url)
        self.assert_still_hidden()
        self.assertTrue(AuditLog.objects.filter(pk=self.history.pk).exists())
