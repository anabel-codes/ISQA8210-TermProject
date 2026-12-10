"""Check spam rejection without sending mail or retaining blocked messages."""
from unittest.mock import patch

from django.core import mail
from django.test import TestCase
from django.urls import reverse

from .models import FailedInquiry
from . import tests as inquiry_fixtures


class InquirySpamTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        inquiry_fixtures.ListingInquiryTests.setUpTestData.__func__(cls)

    def test_both_forms_reject_filled_trap_without_email_or_recovery(self):
        for url in (self.url, reverse("public:general_inquiry")):
            with self.subTest(url=url), patch("inquiries.views.send_inquiry") as send:
                response = self.client.post(url, {**self.good, "contact_website": "https://spam.example"})
                self.assertContains(response, "could not be submitted")
                send.assert_not_called()
                self.assertFalse(FailedInquiry.objects.exists())

    def test_empty_trap_keeps_success_and_failed_delivery_recovery_working(self):
        response = self.client.post(self.url, {**self.good, "contact_website": ""})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(len(mail.outbox), 1)
        with patch("inquiries.views.send_inquiry", side_effect=OSError("offline")):
            response = self.client.post(self.url, {**self.good, "contact_website": ""})
        self.assertContains(response, "saved for the office to recover")
        self.assertEqual(FailedInquiry.objects.count(), 1)
        self.assertEqual(FailedInquiry.objects.get().message, self.good["message"])

    def test_limit_is_shared_by_both_forms_and_rejected_attempts_are_not_retained(self):
        with patch("inquiries.views.send_inquiry") as send:
            for index in range(5):
                url = self.url if index % 2 else reverse("public:general_inquiry")
                self.assertEqual(self.client.post(url, self.good).status_code, 302)
            for url in (self.url, reverse("public:general_inquiry")):
                response = self.client.post(url, self.good)
                self.assertContains(response, "wait ten minutes")
            self.assertEqual(send.call_count, 5)
            self.assertFalse(FailedInquiry.objects.exists())

    def test_expired_window_allows_submission_and_invalid_forms_do_not_use_quota(self):
        session = self.client.session
        session["inquiry_attempts"] = [1.0] * 5
        session.save()
        for _ in range(6):
            self.client.post(self.url, {**self.good, "email": "invalid"})
        with patch("inquiries.views.send_inquiry") as send:
            self.assertEqual(self.client.post(self.url, self.good).status_code, 302)
            send.assert_called_once()
        self.assertEqual(len(self.client.session["inquiry_attempts"]), 1)

    def test_both_pages_render_a_hidden_keyboard_excluded_trap(self):
        for url in (self.detail, reverse("public:about")):
            response = self.client.get(url)
            self.assertContains(response, 'name="contact_website" tabindex="-1" autocomplete="off"')
            self.assertContains(response, '<div hidden aria-hidden="true">')
