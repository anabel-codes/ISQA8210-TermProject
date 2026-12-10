"""Brevo request mapping, delivery failures and private configuration."""

import json
from io import BytesIO, StringIO
from unittest.mock import patch
from urllib.error import HTTPError, URLError

from django.core.exceptions import ImproperlyConfigured
from django.core.mail import EmailMessage
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings
from django.urls import reverse

from .backends import BrevoDeliveryError, BrevoEmailBackend
from .models import FailedInquiry


@override_settings(
    EMAIL_BACKEND="inquiries.backends.BrevoEmailBackend",
    BREVO_API_KEY="test-brevo-key-not-a-live-credential",
    DEFAULT_FROM_EMAIL="CK Real Estate <office@example.org>",
    OFFICE_EMAIL="office@example.org",
    EMAIL_TIMEOUT=10,
)
class BrevoEmailTests(TestCase):
    def message(self):
        """Create a plain-text inquiry with a separate visitor Reply-To."""
        return EmailMessage("Website inquiry", "Test inquiry body", to=["office@example.org"], reply_to=["Visitor <visitor@example.net>"])

    def accepted(self, opener):
        """Return the documented 201 receipt without contacting a provider."""
        response = opener.return_value.__enter__.return_value
        response.status = 201
        response.read.return_value = b'{"messageId":"<accepted@example.org>"}'
        return response

    @patch("inquiries.backends.urlopen")
    def test_request_preserves_office_sender_and_visitor_reply_to(self, opener):
        self.accepted(opener)
        self.assertEqual(self.message().send(), 1)
        request = opener.call_args.args[0]
        self.assertEqual(request.full_url, "https://api.brevo.com/v3/smtp/email")
        self.assertEqual(request.get_method(), "POST")
        self.assertEqual(opener.call_args.kwargs["timeout"], 10)
        payload = json.loads(request.data)
        self.assertEqual(payload["sender"], {"email": "office@example.org", "name": "CK Real Estate"})
        self.assertEqual(payload["to"], [{"email": "office@example.org"}])
        self.assertEqual(payload["replyTo"], {"email": "visitor@example.net", "name": "Visitor"})
        self.assertEqual(payload["textContent"], "Test inquiry body")
        self.assertEqual(request.get_header("Api-key"), "test-brevo-key-not-a-live-credential")

    @patch("inquiries.backends.urlopen")
    def test_html_alternative_preserves_email_and_escapes_visitor_markup(self, opener):
        self.accepted(opener)
        message = self.message()
        message.body = 'Email: visitor@example.net\nLink: https://example.org/listings/13/\n<script>bad()</script> <img src=x onerror=bad()>'
        message.send()
        payload = json.loads(opener.call_args.args[0].data)
        self.assertIn('visitor@example.net', payload["htmlContent"])
        self.assertIn('href="https://example.org/listings/13/"', payload["htmlContent"])
        self.assertIn('&lt;script&gt;', payload["htmlContent"])
        self.assertNotIn('<script>', payload["htmlContent"])
        self.assertNotIn('<img ', payload["htmlContent"])
        self.assertEqual(payload["textContent"], message.body)

    @patch("inquiries.backends.urlopen")
    def test_missing_key_stops_before_any_network_request(self, opener):
        with self.settings(BREVO_API_KEY=""):
            with self.assertRaises(ImproperlyConfigured):
                self.message().send()
        opener.assert_not_called()

    @patch("inquiries.backends.urlopen")
    def test_provider_errors_do_not_expose_response_bodies(self, opener):
        for status in (400, 401, 429, 500):
            with self.subTest(status=status):
                opener.side_effect = HTTPError("https://api.brevo.com/v3/smtp/email", status, "provider error", {}, BytesIO(b"Private visitor message and credentials"))
                with self.assertRaises(BrevoDeliveryError) as caught:
                    self.message().send()
                self.assertEqual(str(caught.exception), f"Brevo rejected the email (HTTP {status}).")

    @patch("inquiries.backends.urlopen")
    def test_timeout_and_connection_failure_are_reported_safely(self, opener):
        for error in (TimeoutError("private diagnostic"), URLError("private diagnostic")):
            with self.subTest(error=type(error).__name__):
                opener.side_effect = error
                with self.assertRaises(BrevoDeliveryError) as caught:
                    self.message().send()
                self.assertNotIn("private diagnostic", str(caught.exception))

    @patch("inquiries.backends.urlopen")
    def test_invalid_or_missing_receipt_is_not_counted_as_success(self, opener):
        response = self.accepted(opener)
        for body in (b"not json", b"{}", b"[]", b'{"messageId":null}'):
            with self.subTest(body=body):
                response.read.return_value = body
                with self.assertRaises(BrevoDeliveryError):
                    self.message().send()
        response.status = 200
        with self.assertRaises(BrevoDeliveryError):
            self.message().send()

    @patch("inquiries.backends.urlopen")
    def test_fail_silently_returns_zero(self, opener):
        opener.side_effect = URLError("offline")
        self.assertEqual(self.message().send(fail_silently=True), 0)

    @patch("inquiries.backends.urlopen")
    def test_empty_recipient_list_does_not_contact_brevo(self, opener):
        self.assertEqual(BrevoEmailBackend().send_messages([EmailMessage("Subject", "Body")]), 0)
        opener.assert_not_called()

    @patch("inquiries.backends.urlopen")
    def test_failed_api_delivery_saves_inquiry_for_recovery(self, opener):
        opener.side_effect = URLError("offline")
        data = {"name": "Test Visitor", "email": "visitor@example.net", "message": "Test inquiry for the office"}
        with self.assertLogs("inquiries", level="ERROR"):
            response = self.client.post(reverse("public:general_inquiry"), data)
        self.assertContains(response, "saved for the office to recover")
        saved = FailedInquiry.objects.get()
        self.assertEqual(saved.email, data["email"])
        self.assertEqual(saved.message, data["message"])

    @patch("inquiries.backends.urlopen")
    def test_successful_api_delivery_does_not_create_recovery_record(self, opener):
        self.accepted(opener)
        response = self.client.post(reverse("public:general_inquiry"), {"name": "Test Visitor", "email": "visitor@example.net", "message": "Test inquiry for the office"})
        self.assertEqual(response.status_code, 302)
        self.assertFalse(FailedInquiry.objects.exists())


class BrevoSetupTests(TestCase):
    def test_setup_writes_api_settings_without_requesting_gmail_password(self):
        output = StringIO()
        with patch("inquiries.management.commands.configure_brevo.getpass", return_value="test-brevo-key-not-a-live-credential"):
            with patch("inquiries.management.commands.configure_brevo.set_key") as save:
                call_command("configure_brevo", sender="sender@example.org", stdout=output)
        values = {args[1]: args[2] for args, _ in save.call_args_list}
        self.assertEqual(values["DJANGO_EMAIL_BACKEND"], "inquiries.backends.BrevoEmailBackend")
        self.assertEqual(values["DEFAULT_FROM_EMAIL"], "sender@example.org")
        self.assertEqual(values["OFFICE_EMAIL"], "ckestate.b@gmail.com")
        self.assertNotIn("EMAIL_HOST_PASSWORD", values)
        self.assertNotIn("test-brevo-key-not-a-live-credential", output.getvalue())

    def test_invalid_key_changes_nothing(self):
        with patch("inquiries.management.commands.configure_brevo.getpass", return_value="short"):
            with patch("inquiries.management.commands.configure_brevo.set_key") as save:
                with self.assertRaises(CommandError):
                    call_command("configure_brevo", stdout=StringIO())
                save.assert_not_called()

    def test_invalid_address_never_requests_api_key(self):
        with patch("inquiries.management.commands.configure_brevo.getpass") as prompt:
            with self.assertRaises(CommandError):
                call_command("configure_brevo", address="invalid", stdout=StringIO())
            prompt.assert_not_called()
