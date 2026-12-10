from decimal import Decimal
from io import StringIO
from unittest.mock import patch

from django.contrib.auth.models import Group, User
from django.core.management import call_command
from django.test import Client, TestCase
from django.urls import reverse

from reports.audit import record
from reports.models import AuditLog

from .models import Listing, ListingPhoto, ListingStatus, Neighborhood, PriceRange, PropertyType


class ListingPriceTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_lookups", stdout=StringIO())
        cls.owner = User.objects.create_user("owner")
        cls.admin = User.objects.create_user("editor")
        cls.admin.groups.add(Group.objects.create(name="Administrators"))
        cls.listing = Listing.objects.create(
            street_address="4812 Underwood Avenue", zip_code="68132", price=399999,
            bedrooms=3, bathrooms=2, square_feet=1600,
            property_type=PropertyType.objects.first(), neighborhood=Neighborhood.objects.first(),
            administrator=cls.owner, last_modified_by=cls.owner, is_featured=True,
            current_status=ListingStatus.objects.get(name=ListingStatus.AVAILABLE),
            description="Original description", features=["Fireplace"],
        )
        ListingPhoto.objects.create(
            listing=cls.listing, image_file="listings/kept.jpg", display_order=1,
            alternative_text="Front of home",
        )
        record(cls.owner, "created", "Listing", cls.listing.pk, "Original creation event")
        cls.url = reverse("listings_admin:price", args=[cls.listing.pk])

    def setUp(self):
        self.client.force_login(self.admin)
        self.original = Listing.objects.values().get(pk=self.listing.pk)
        self.history = list(AuditLog.objects.values().order_by("pk"))
        self.photos = list(ListingPhoto.objects.values())

    def assert_unchanged(self):
        self.assertEqual(Listing.objects.values().get(pk=self.listing.pk), self.original)
        self.assertEqual(list(AuditLog.objects.values().order_by("pk")), self.history)
        self.assertEqual(list(ListingPhoto.objects.values()), self.photos)

    def test_crossing_band_boundary_updates_price_band_and_audit_only(self):
        self.assertContains(self.client.get(reverse("listings_admin:list")), self.url)
        response = self.client.get(self.url)
        self.assertContains(response, "Save price")
        self.assertEqual(response.context["form"].initial["price"], "399,999")
        self.assertRedirects(self.client.post(self.url, {"price": "$400,000"}), reverse("listings_admin:list"))
        updated = Listing.objects.values().get(pk=self.listing.pk)
        self.assertEqual(updated["price"], Decimal("400000"))
        self.assertNotEqual(updated["price_range_id"], self.original["price_range_id"])
        self.assertEqual(updated["price_range_id"], PriceRange.for_price(400000).pk)
        self.assertEqual(updated["last_modified_by_id"], self.admin.pk)
        changed = {"price", "price_range_id", "last_modified_by_id", "date_updated"}
        for field in self.original.keys() - changed:
            self.assertEqual(updated[field], self.original[field], field)
        self.assertEqual(list(ListingPhoto.objects.values()), self.photos)
        entry = AuditLog.objects.get(action="price_changed")
        self.assertEqual(entry.administrator, self.admin)
        self.assertEqual((entry.entity_name, entry.entity_id), ("Listing", self.listing.pk))
        self.assertIn("$399,999.00", entry.change_summary)
        self.assertIn("$400,000.00", entry.change_summary)
        self.assertEqual(list(AuditLog.objects.filter(pk__in=[row["id"] for row in self.history]).values().order_by("pk")), self.history)

    def test_invalid_prices_preserve_listing_and_audit(self):
        for price in ("", "abc", "NaN", "Infinity", "-1", "0", "999", "50,000,001"):
            with self.subTest(price=price):
                response = self.client.post(self.url, {"price": price})
                self.assertEqual(response.status_code, 200)
                self.assertIn("price", response.context["form"].errors)
                self.assert_unchanged()

    def test_dialog_shows_validation_and_leaves_success_message_for_the_table(self):
        headers = {"X-Listing-Dialog": "1"}
        self.assertContains(self.client.get(self.url, headers=headers), "pricePreview")
        response = self.client.post(self.url, {"price": "invalid"}, headers=headers)
        self.assertContains(response, "aria-invalid", status_code=422)
        self.assert_unchanged()
        response = self.client.post(self.url, {"price": "410000"}, headers=headers)
        self.assertEqual(response.status_code, 204)
        listing_table = self.client.get(reverse("listings_admin:list"), {"q": "Underwood"})
        self.assertContains(listing_table, "$410,000")
        self.assertContains(listing_table, "Listing price saved.")

    def test_management_details_include_hidden_listings_and_require_admin(self):
        self.listing.is_active = False
        self.listing.save(update_fields=["is_active"])
        url = reverse("listings_admin:detail", args=[self.listing.pk])
        response = self.client.get(url, headers={"X-Listing-Dialog": "1"})
        for detail in ("Hidden", "Fireplace", "Original description", "Front of home"):
            self.assertContains(response, detail)
        self.assertContains(self.client.get(url), "4812 Underwood Avenue")
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(url).status_code, 403)

    def test_unchanged_price_preserves_entire_listing_and_audit_history(self):
        for price in ("399999", "$399,999.00", "399999.1"):
            with self.subTest(price=price):
                self.assertRedirects(self.client.post(self.url, {"price": price}), reverse("listings_admin:list"))
                self.assert_unchanged()

    def test_audit_failure_rolls_back_price_and_band(self):
        with patch("listings.views_admin.record", side_effect=RuntimeError("Audit failed")):
            with self.assertRaises(RuntimeError):
                self.client.post(self.url, {"price": "400000"})
        self.assert_unchanged()

    def test_get_and_cancel_preserve_listing_and_audit(self):
        self.assertContains(self.client.get(self.url), f'href="{reverse("listings_admin:list")}">Cancel</a>')
        self.client.get(reverse("listings_admin:list"))
        self.assert_unchanged()

    def test_administrator_required(self):
        self.client.logout()
        for method in (self.client.get, self.client.post):
            self.assertEqual(method(self.url, {"price": "400000"}).status_code, 302)
        self.client.force_login(self.owner)
        for method in (self.client.get, self.client.post):
            self.assertEqual(method(self.url, {"price": "400000"}).status_code, 403)
        self.assertEqual(Listing.objects.values().get(pk=self.listing.pk), self.original)
        self.assertFalse(AuditLog.objects.filter(action="price_changed").exists())

    def test_csrf_and_method_protection(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.admin)
        self.assertEqual(client.post(self.url, {"price": "400000"}).status_code, 403)
        self.assertEqual(self.client.delete(self.url).status_code, 405)
        self.assertEqual(Listing.objects.values().get(pk=self.listing.pk), self.original)
        self.assertFalse(AuditLog.objects.filter(action="price_changed").exists())

    def test_hidden_and_missing_listings_rejected(self):
        Listing.objects.filter(pk=self.listing.pk).update(is_active=False)
        for url in (self.url, reverse("listings_admin:price", args=[999999])):
            for method in (self.client.get, self.client.post):
                self.assertEqual(method(url, {"price": "400000"}).status_code, 404)
        self.assertNotContains(self.client.get(reverse("listings_admin:list") + "?tab=hidden"), self.url)
        self.assertFalse(AuditLog.objects.filter(action="price_changed").exists())
