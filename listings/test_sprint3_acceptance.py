"""Independent acceptance checks for photo details and $50,000 price boundaries."""

from io import StringIO

from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from reports.models import SearchLog

from .models import Listing, ListingPhoto, ListingStatus, Neighborhood, PriceRange, PropertyType


class VisitorAcceptanceTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_lookups", stdout=StringIO())
        owner = User.objects.create_user("acceptance_owner")
        cls.homes = {}
        for name, price, active in [
            ("Below", 299999, True), ("Lower", 300000, True),
            ("Inside", 349999, True), ("Upper", 350000, True),
            ("Hidden", 320000, False),
        ]:
            cls.homes[name] = Listing.objects.create(
                street_address=f"{name} Boundary Road", city="Papillion", zip_code="68046",
                price=price, description="<p>Acceptance fixture in a disposable database.</p>",
                features=["Deck"], bedrooms=3, bathrooms=2, square_feet=1500,
                property_type=PropertyType.objects.first(), neighborhood=Neighborhood.objects.first(),
                current_status=ListingStatus.objects.get(name="Available"),
                administrator=owner, last_modified_by=owner, is_active=active,
            )

    def test_details_render_all_four_uploaded_photos(self):
        home = self.homes["Lower"]
        for order in range(1, 5):
            ListingPhoto.objects.create(
                listing=home, image_file=f"listings/photo-{order}.jpg", display_order=order,
                alternative_text=f"Property photograph {order}",
            )
        response = self.client.get(reverse("public:listing_detail", args=[home.pk]))
        for order in range(1, 5):
            self.assertContains(response, f'listings/photo-{order}.jpg')
            self.assertContains(response, f'alt="Property photograph {order}"')
        self.assertNotContains(response, "Property photos pending")

    @override_settings(OFFICE_EMAIL="office@ck-realty.test")
    def test_details_offer_a_contact_link_with_the_property_subject(self):
        home = self.homes["Lower"]
        response = self.client.get(reverse("public:listing_detail", args=[home.pk]))
        self.assertContains(response, 'mailto:office@ck-realty.test?subject=Lower%20Boundary%20Road')
        self.assertNotContains(response, "This inbox is not monitored")

    @override_settings(OFFICE_EMAIL="")
    def test_unconfigured_office_uses_a_clearly_labeled_demo_address(self):
        response = self.client.get(reverse("public:listing_detail", args=[self.homes["Lower"].pk]))
        self.assertContains(response, "office@ckrealestate.example")
        self.assertContains(response, "This inbox is not monitored")

    def test_price_band_includes_lower_and_excludes_upper_and_hidden_listings(self):
        band = PriceRange.objects.get(lower_value=300000)
        response = self.client.get(reverse("public:listing_list"), {"band": band.pk})
        self.assertQuerySetEqual(response.context["listings"].order_by("price"),
                                 [self.homes["Lower"], self.homes["Inside"]], transform=lambda x: x)

    def test_clearing_the_band_restores_all_active_homes(self):
        response = self.client.get(reverse("public:listing_list"))
        self.assertEqual(response.context["listings"].count(), 4)
        self.assertNotContains(response, "Hidden Boundary Road")

    def test_invalid_band_does_not_crash_the_browse_page(self):
        response = self.client.get(reverse("public:listing_list"), {"band": "invalid"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["listings"].count(), 4)

    def test_browse_shows_each_property_city(self):
        response = self.client.get(reverse("public:listing_list"))
        self.assertContains(response, "Papillion")

    def test_submitted_price_search_records_one_completed_search(self):
        band = PriceRange.objects.get(lower_value=300000)
        self.client.get(reverse("public:listing_list"), {"band": band.pk, "search": "1"})
        entry = SearchLog.objects.get()
        self.assertTrue(entry.is_completed)
        self.assertEqual(entry.price_range, band)
        self.assertIsNone(entry.neighborhood)
        self.assertIsNone(entry.property_type)

    def test_unfiltered_or_invalid_search_is_not_counted(self):
        for params in ({}, {"search": "1"}, {"band": "invalid", "search": "1"}):
            self.client.get(reverse("public:listing_list"), params)
        self.assertEqual(SearchLog.objects.count(), 0)

    def test_filter_link_without_submitting_search_is_not_counted(self):
        self.client.get(reverse("public:listing_list"), {"hood": "Benson"})
        self.assertEqual(SearchLog.objects.count(), 0)

    def test_combined_search_records_the_selected_lookups(self):
        band = PriceRange.objects.get(lower_value=300000)
        home = self.homes["Lower"]
        self.client.get(reverse("public:listing_list"), {
            "hood": home.neighborhood.name, "type": home.property_type.name,
            "band": band.pk, "search": "1",
        })
        entry = SearchLog.objects.get()
        self.assertEqual((entry.neighborhood, entry.property_type, entry.price_range),
                         (home.neighborhood, home.property_type, band))
