"""US-16: a visitor inquiry about one listing is emailed to the office (never stored)."""

from io import StringIO
from smtplib import SMTPException
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core import mail
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse

from listings.models import Listing, ListingStatus, Neighborhood, PropertyType


@override_settings(OFFICE_EMAIL="office@ckrealestate.example")
class ListingInquiryTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_lookups", stdout=StringIO())
        owner = User.objects.create_user("owner")
        cls.listing = Listing.objects.create(
            street_address="4812 Underwood Avenue", city="Omaha", zip_code="68132", price=399999,
            bedrooms=3, bathrooms=2, square_feet=1600,
            property_type=PropertyType.objects.first(), neighborhood=Neighborhood.objects.first(),
            administrator=owner, last_modified_by=owner,
            current_status=ListingStatus.objects.get(name=ListingStatus.AVAILABLE),
            description="Original description", features=["Fireplace"],
        )
        cls.url = reverse("public:listing_inquiry", args=[cls.listing.pk])
        cls.detail = reverse("public:listing_detail", args=[cls.listing.pk])
        cls.good = {"name": "Sam Visitor", "email": "sam@example.org", "message": "Is the house still available to see?"}

    def test_listing_page_has_the_form(self):
        response = self.client.get(self.detail)
        self.assertContains(response, f'action="{self.url}#contact"')
        for field in ("name", "email", "message"):
            self.assertContains(response, f'name="{field}"')

    def test_valid_inquiry_is_emailed_to_the_office_with_listing_and_reply_to(self):
        response = self.client.post(self.url, self.good)
        self.assertRedirects(response, f"{self.detail}?inquiry=sent#contact", fetch_redirect_response=False)
        self.assertEqual(len(mail.outbox), 1)
        sent = mail.outbox[0]
        self.assertEqual(sent.to, ["office@ckrealestate.example"])
        self.assertEqual(sent.reply_to, ["sam@example.org"])
        self.assertIn("4812 Underwood Avenue", sent.subject)
        for text in ("Sam Visitor", "sam@example.org", "Is the house still available", self.detail):
            self.assertIn(text, sent.body)
        self.assertContains(self.client.get(f"{self.detail}?inquiry=sent"), "Your message was sent")

    def test_invalid_email_asks_the_visitor_to_correct_it(self):
        response = self.client.post(self.url, {**self.good, "email": "not-an-email"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "does not look right")
        self.assertContains(response, 'value="Sam Visitor"')
        self.assertEqual(len(mail.outbox), 0)

    def test_missing_fields_show_what_to_fix(self):
        response = self.client.post(self.url, {"name": "", "email": "", "message": ""})
        for text in ("Enter your name", "Enter your email", "Write a short message"):
            self.assertContains(response, text)
        self.assertEqual(len(mail.outbox), 0)

    def test_only_post_is_accepted(self):
        self.assertEqual(self.client.get(self.url).status_code, 405)

    def test_hidden_or_unknown_listing_gets_no_inquiry(self):
        Listing.objects.filter(pk=self.listing.pk).update(is_active=False)
        self.assertEqual(self.client.post(self.url, self.good).status_code, 404)
        self.assertEqual(self.client.post(reverse("public:listing_inquiry", args=[9999]), self.good).status_code, 404)
        self.assertEqual(len(mail.outbox), 0)

    def test_sending_failure_is_logged_and_explained_not_a_server_error(self):
        with patch("django.core.mail.message.EmailMessage.send", side_effect=SMTPException("down")):
            with self.assertLogs("inquiries", level="ERROR") as logs:
                response = self.client.post(self.url, self.good)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "could not be sent")
        self.assertIn("saved recovery record", logs.output[0])
        self.assertNotIn("Is the house still available", logs.output[0])

    def test_office_address_follows_the_setting_when_no_profile_exists(self):
        with self.settings(OFFICE_EMAIL="front@ckrealestate.com"):
            self.client.post(self.url, self.good)
        self.assertEqual(mail.outbox[0].to, ["front@ckrealestate.com"])


@override_settings(OFFICE_EMAIL="office@ckrealestate.example")
class GeneralInquiryTests(TestCase):
    """US-18: the profile page form reuses the same form and email code, with no listing."""

    @classmethod
    def setUpTestData(cls):
        cls.url = reverse("public:general_inquiry")
        cls.about = reverse("public:about")
        cls.good = {"name": "Pat Visitor", "email": "pat@example.org", "message": "Do you work in Papillion?"}

    def test_profile_page_has_the_contact_form(self):
        response = self.client.get(self.about)
        self.assertContains(response, f'action="{self.url}#write"')
        for field in ("name", "email", "message"):
            self.assertContains(response, f'name="{field}"')

    def test_message_is_emailed_to_the_office_with_contact_details(self):
        response = self.client.post(self.url, self.good)
        self.assertRedirects(response, f"{self.about}?inquiry=sent#write", fetch_redirect_response=False)
        self.assertEqual(len(mail.outbox), 1)
        sent = mail.outbox[0]
        self.assertEqual(sent.to, ["office@ckrealestate.example"])
        self.assertEqual(sent.reply_to, ["pat@example.org"])
        for text in ("Pat Visitor", "pat@example.org", "Do you work in Papillion?"):
            self.assertIn(text, sent.body)
        self.assertNotIn("Listing:", sent.body)
        self.assertContains(self.client.get(f"{self.about}?inquiry=sent"), "Your message was sent")

    def test_invalid_email_shows_errors_on_the_profile_page(self):
        response = self.client.post(self.url, {**self.good, "email": "nope"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "does not look right")
        self.assertTemplateUsed(response, "public/about.html")
        self.assertContains(response, 'value="Pat Visitor"')
        self.assertEqual(len(mail.outbox), 0)

    def test_sending_failure_is_logged_and_explained(self):
        with patch("django.core.mail.message.EmailMessage.send", side_effect=SMTPException("down")):
            with self.assertLogs("inquiries", level="ERROR") as logs:
                response = self.client.post(self.url, self.good)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "could not be sent")
        self.assertIn("saved recovery record", logs.output[0])
        self.assertNotIn("Do you work in Papillion?", logs.output[0])

    def test_only_post_is_accepted(self):
        self.assertEqual(self.client.get(self.url).status_code, 405)
