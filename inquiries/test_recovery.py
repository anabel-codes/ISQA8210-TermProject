"""Failed inquiry retention, administrator recovery and safe resend behavior."""
from smtplib import SMTPException
from unittest.mock import patch

from django.contrib.auth.models import Group, User
from django.core import mail
from django.test import Client, TestCase
from django.urls import reverse

from reports.models import AuditLog
from .models import FailedInquiry


class InquiryRecoveryTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_user("recovery_admin")
        cls.admin.groups.add(Group.objects.create(name="Administrators"))
        cls.visitor = User.objects.create_user("recovery_visitor")
        cls.data = {"name": "Test Visitor", "email": "visitor@example.org", "message": "Private test message"}
        cls.inquiry = FailedInquiry.objects.create(**cls.data)
        cls.index = reverse("inquiries:failed")
        cls.retry = reverse("inquiries:retry", args=[cls.inquiry.pk])

    def test_failed_delivery_is_retained_without_message_in_logs(self):
        with patch("inquiries.views.send_inquiry", side_effect=SMTPException("down")):
            with self.assertLogs("inquiries", level="ERROR") as logs:
                response = self.client.post(reverse("public:general_inquiry"), self.data)
        self.assertContains(response, "saved for the office to recover")
        self.assertEqual(FailedInquiry.objects.count(), 2)
        self.assertNotIn(self.data["message"], " ".join(logs.output))
        self.assertNotIn(self.data["email"], " ".join(logs.output))

    def test_successful_delivery_does_not_create_a_recovery_record(self):
        before = FailedInquiry.objects.count()
        self.client.post(reverse("public:general_inquiry"), self.data)
        self.assertEqual(FailedInquiry.objects.count(), before)
        self.assertEqual(len(mail.outbox), 1)

    def test_anonymous_cannot_read_or_resend(self):
        self.assertEqual(self.client.get(self.index).status_code, 302)
        self.assertEqual(self.client.post(self.retry).status_code, 302)
        self.assertEqual(len(mail.outbox), 0)

    def test_nonadministrator_cannot_read_or_resend(self):
        self.client.force_login(self.visitor)
        self.assertEqual(self.client.get(self.index).status_code, 403)
        self.assertEqual(self.client.post(self.retry).status_code, 403)
        self.assertEqual(len(mail.outbox), 0)

    def test_retry_requires_post_and_csrf(self):
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(self.retry).status_code, 405)
        protected = Client(enforce_csrf_checks=True)
        protected.force_login(self.admin)
        self.assertEqual(protected.post(self.retry).status_code, 403)

    def test_admin_can_review_escaped_message(self):
        FailedInquiry.objects.filter(pk=self.inquiry.pk).update(message="<script>bad()</script>")
        self.client.force_login(self.admin)
        response = self.client.get(self.index)
        self.assertContains(response, "&lt;script&gt;bad()&lt;/script&gt;")
        self.assertNotContains(response, "<script>bad()</script>")

    def test_successful_retry_is_recorded_and_not_sent_twice(self):
        self.client.force_login(self.admin)
        self.assertRedirects(self.client.post(self.retry), self.index)
        self.client.post(self.retry)
        self.inquiry.refresh_from_db()
        self.assertIsNotNone(self.inquiry.sent_at)
        self.assertEqual(self.inquiry.resent_by, self.admin)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].reply_to, [self.data["email"]])
        self.assertEqual(AuditLog.objects.get(action="inquiry_resent").administrator, self.admin)

    def test_failed_retry_preserves_pending_record(self):
        self.client.force_login(self.admin)
        with patch("inquiries.views.send_inquiry", side_effect=SMTPException("down")):
            with self.assertLogs("inquiries", level="ERROR"):
                self.client.post(self.retry)
        self.inquiry.refresh_from_db()
        self.assertIsNone(self.inquiry.sent_at)
        self.assertEqual(self.inquiry.message, self.data["message"])
        self.assertFalse(AuditLog.objects.filter(action="inquiry_resent").exists())

    def test_backend_returning_zero_is_retained_as_a_failure(self):
        before = FailedInquiry.objects.count()
        with patch("django.core.mail.message.EmailMessage.send", return_value=0):
            with self.assertLogs("inquiries", level="ERROR"):
                response = self.client.post(reverse("public:general_inquiry"), self.data)
        self.assertContains(response, "saved for the office to recover")
        self.assertEqual(FailedInquiry.objects.count(), before + 1)
