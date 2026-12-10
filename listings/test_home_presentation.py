"""Homepage property photographs must follow the same visibility rules as listings."""
from io import StringIO

from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from .models import Listing, ListingPhoto, ListingStatus, Neighborhood, PropertyType
from .test_utils import IsolatedPhotoStorage, photo_uploads


class HomePresentationTests(IsolatedPhotoStorage, TestCase):
    def setUp(self):
        call_command("seed_lookups", stdout=StringIO())
        user = User.objects.create_user("homepage_editor")
        self.listings = []
        for index, active in enumerate((True, True, False)):
            listing = Listing.objects.create(
                street_address=f"{index + 1} Test Street", city="Omaha", zip_code="68104",
                price=300000, bedrooms=3, bathrooms=2, square_feet=1500,
                property_type=PropertyType.objects.first(), neighborhood=Neighborhood.objects.first(),
                current_status=ListingStatus.objects.get(name="Available"),
                administrator=user, last_modified_by=user, is_active=active,
            )
            ListingPhoto.objects.create(listing=listing, display_order=1,
                                        image_file=photo_uploads()["photo_1"], alternative_text=f"Home {index}")
            self.listings.append(listing)

    def test_broker_section_uses_distinct_active_listing_photos(self):
        response = self.client.get(reverse("public:home"))
        photos = response.context["about_photos"]
        self.assertEqual({photo.listing_id for photo in photos}, {row.pk for row in self.listings[:2]})
        self.assertNotContains(response, self.listings[2].cover_photo.image_file.url)
        self.assertEqual(response.context["total"], 2)
        self.assertContains(response, "Monday to Friday, 8 am to 4 pm")

    def test_empty_site_has_no_empty_uploaded_photo_frames(self):
        Listing.objects.update(is_active=False)
        response = self.client.get(reverse("public:home"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["about_photos"], [])
        self.assertContains(response, "about-without-photos")
