from datetime import timedelta
from io import StringIO

from django.contrib.auth.models import Group, User
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from reports.models import AuditLog

from .models import Listing, ListingStatus, Neighborhood, PropertyType


class ListingStatusTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_lookups", stdout=StringIO())
        owner = User.objects.create_user("carlos")
        cls.editor = User.objects.create_user("janet")
        cls.editor.groups.add(Group.objects.create(name="Administrators"))
        cls.listing = Listing.objects.create(
            street_address="4812 Underwood Avenue", zip_code="68132",
            property_type=PropertyType.objects.first(), neighborhood=Neighborhood.objects.first(),
            bedrooms=3, bathrooms=2, square_feet=1600, price=400000,
            administrator=owner, last_modified_by=owner, is_featured=True,
            current_status=ListingStatus.objects.get(name=ListingStatus.AVAILABLE),
        )
        cls.sold = ListingStatus.objects.get(name=ListingStatus.SOLD)
        cls.url = reverse("listings_admin:status", args=[cls.listing.pk])

    def setUp(self):
        self.client.force_login(self.editor)

    def test_status_updates_the_listing_and_attributes_the_change(self):
        today = timezone.localdate()
        self.assertContains(self.client.get(reverse("listings_admin:list")), self.url)
        self.assertContains(self.client.get(self.url), "Save status")
        response = self.client.post(self.url, {"status": self.sold.pk, "date_sold": today})
        self.assertRedirects(response, reverse("listings_admin:list"))
        self.listing.refresh_from_db()
        self.assertEqual(self.listing.current_status, self.sold)
        self.assertEqual(self.listing.date_sold, today)
        self.assertFalse(self.listing.is_featured)
        self.assertEqual(self.listing.administrator.username, "carlos")
        self.assertEqual(self.listing.last_modified_by, self.editor)
        entry = AuditLog.objects.get(action="status_changed", entity_id=self.listing.pk)
        self.assertEqual(entry.administrator, self.editor)
        self.assertIn("Available → Sold", entry.change_summary)
        self.client.post(self.url, {"status": self.sold.pk, "date_sold": today})
        self.assertEqual(AuditLog.objects.filter(action="status_changed").count(), 1)

    def test_missing_and_future_sale_dates_are_rejected(self):
        for date in ("", timezone.localdate() + timedelta(days=1)):
            with self.subTest(date=date):
                response = self.client.post(self.url, {"status": self.sold.pk, "date_sold": date})
                self.assertTrue(response.context["form"].errors["date_sold"])
        self.listing.refresh_from_db()
        self.assertEqual(self.listing.current_status.name, ListingStatus.AVAILABLE)
        self.assertFalse(AuditLog.objects.filter(action="status_changed").exists())

    def test_non_admin_cannot_update_status(self):
        self.client.force_login(self.listing.administrator)
        response = self.client.post(self.url, {"status": self.sold.pk, "date_sold": timezone.localdate()})
        self.assertEqual(response.status_code, 403)
        self.assertFalse(AuditLog.objects.filter(action="status_changed").exists())

    def test_status_dialog_requires_sale_date_and_can_save_after_correction(self):
        headers = {"X-Listing-Dialog": "1"}
        self.assertContains(self.client.get(self.url, headers=headers), "Save status")
        response = self.client.post(self.url, {"status": self.sold.pk}, headers=headers)
        self.assertContains(response, "Enter the date the listing sold.", status_code=422)
        response = self.client.post(self.url, {"status": self.sold.pk, "date_sold": timezone.localdate()}, headers=headers)
        self.assertEqual(response.status_code, 204)
        self.listing.refresh_from_db()
        self.assertEqual(self.listing.current_status, self.sold)
