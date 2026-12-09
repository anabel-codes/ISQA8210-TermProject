from datetime import date
from io import StringIO

from django.contrib.auth.models import Group, User
from django.core.management import call_command
from django.test import Client, TestCase
from django.urls import reverse

from reports.models import AuditLog

from .models import Listing, ListingPhoto, ListingStatus, Neighborhood, PropertyType


class ListingHideTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_lookups", stdout=StringIO())
        cls.owner = User.objects.create_user("carlos")
        cls.editor = User.objects.create_user("janet")
        cls.editor.groups.add(Group.objects.create(name="Administrators"))
        fields = dict(
            zip_code="68132", price=400000, bedrooms=3, bathrooms=2, square_feet=1600,
            property_type=PropertyType.objects.first(), neighborhood=Neighborhood.objects.first(),
            administrator=cls.owner, last_modified_by=cls.owner,
            current_status=ListingStatus.objects.get(name=ListingStatus.SOLD),
            date_sold=date(2026, 1, 1),
        )
        cls.listing = Listing.objects.create(street_address="4812 Underwood Avenue", **fields)
        cls.other = Listing.objects.create(street_address="123 Other Street", **fields)
        cls.photo = ListingPhoto.objects.create(
            listing=cls.listing, image_file="listings/kept.jpg", display_order=1,
            alternative_text="Front of home",
        )
        cls.url = reverse("listings_admin:hide", args=[cls.listing.pk])

    def setUp(self):
        self.client.force_login(self.editor)

    def test_confirm_hides_only_one_listing_preserving_sale_photos_and_audit(self):
        self.assertContains(self.client.get(reverse("listings_admin:list")), self.url)
        self.assertRedirects(
            self.client.post(self.url), reverse("listings_admin:list") + "?tab=hidden",
        )
        self.listing.refresh_from_db()
        self.other.refresh_from_db()
        self.photo.refresh_from_db()
        self.assertFalse(self.listing.is_active)
        self.assertTrue(self.other.is_active)
        self.assertEqual(self.listing.current_status.name, ListingStatus.SOLD)
        self.assertEqual(self.listing.date_sold, date(2026, 1, 1))
        self.assertEqual(self.listing.administrator, self.owner)
        self.assertEqual(self.listing.last_modified_by, self.editor)
        self.assertEqual(self.photo.listing_id, self.listing.pk)
        self.assertEqual(self.photo.image_file.name, "listings/kept.jpg")
        entry = AuditLog.objects.get(action="hidden", entity_name="Listing", entity_id=self.listing.pk)
        self.assertEqual(entry.administrator, self.editor)
        self.assertIn(self.listing.street_address, entry.change_summary)
        self.assertContains(self.client.get(reverse("listings_admin:list") + "?tab=hidden"), self.listing.street_address)
        self.assertNotContains(self.client.get(reverse("listings_admin:list")), self.listing.street_address)
        for name in ("public:listing_list", "public:home"):
            self.assertNotContains(self.client.get(reverse(name)), self.listing.street_address)
        self.assertEqual(self.client.post(self.url).status_code, 404)
        self.assertEqual(AuditLog.objects.filter(action="hidden").count(), 1)

    def test_confirmation_and_cancel_leave_listing_unchanged(self):
        response = self.client.get(self.url)
        self.assertContains(response, "Hide this Sold listing")
        self.assertContains(response, 'name="csrfmiddlewaretoken"')
        self.assertContains(response, f'href="{reverse("listings_admin:list")}">Cancel</a>')
        self.client.get(reverse("listings_admin:list"))
        self.listing.refresh_from_db()
        self.assertTrue(self.listing.is_active)
        self.assertEqual(self.listing.last_modified_by, self.owner)
        self.assertFalse(AuditLog.objects.filter(action="hidden").exists())

    def test_non_sold_listings_rejected_even_after_confirmation(self):
        self.client.get(self.url)
        for status in (ListingStatus.AVAILABLE, ListingStatus.PENDING):
            self.listing.current_status = ListingStatus.objects.get(name=status)
            self.listing.save()
            for method in (self.client.get, self.client.post):
                self.assertEqual(method(self.url).status_code, 400)
            self.assertNotContains(self.client.get(reverse("listings_admin:list")), self.url)
        self.listing.refresh_from_db()
        self.assertTrue(self.listing.is_active)
        self.assertFalse(AuditLog.objects.filter(action="hidden").exists())

    def test_administrator_required(self):
        self.client.logout()
        for method in (self.client.get, self.client.post):
            self.assertEqual(method(self.url).status_code, 302)
        self.client.force_login(self.owner)
        for method in (self.client.get, self.client.post):
            self.assertEqual(method(self.url).status_code, 403)
        self.listing.refresh_from_db()
        self.assertTrue(self.listing.is_active)
        self.assertFalse(AuditLog.objects.filter(action="hidden").exists())

    def test_csrf_and_method_protection(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.editor)
        self.assertEqual(client.post(self.url).status_code, 403)
        self.assertEqual(self.client.delete(self.url).status_code, 405)
        self.listing.refresh_from_db()
        self.assertTrue(self.listing.is_active)
        self.assertFalse(AuditLog.objects.filter(action="hidden").exists())
