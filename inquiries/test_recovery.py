"""Failed inquiry retention, administrator recovery and safe resend behavior."""
from smtplib import SMTPException
from unittest.mock import patch

from django.contrib.auth.models import Group, User
from django.core import mail
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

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
        response = self.client.get(reverse("inquiries:detail", args=[self.inquiry.pk]))
        self.assertContains(response, "&lt;script&gt;bad()&lt;/script&gt;")
        self.assertNotContains(response, "<script>bad()</script>")

    def test_private_detail_requires_administrator_and_get(self):
        url = reverse("inquiries:detail", args=[self.inquiry.pk])
        self.assertEqual(self.client.get(url).status_code, 302)
        self.client.force_login(self.visitor)
        self.assertEqual(self.client.get(url).status_code, 403)
        self.client.force_login(self.admin)
        self.assertEqual(self.client.post(url).status_code, 405)
        self.assertEqual(self.client.get(reverse("inquiries:detail", args=[999999])).status_code, 404)

    def test_table_links_to_detail_without_exposing_the_full_message(self):
        self.client.force_login(self.admin)
        response = self.client.get(self.index)
        self.assertContains(response, reverse("inquiries:detail", args=[self.inquiry.pk]))
        self.assertNotContains(response, self.data["message"])
        self.assertNotContains(response, "data-inquiry-retry")
        self.client.get(reverse("inquiries:detail", args=[self.inquiry.pk]))
        self.assertEqual(len(mail.outbox), 0)

    def test_search_finds_messages_beyond_the_first_page(self):
        self.client.force_login(self.admin)
        for n in range(24):
            FailedInquiry.objects.create(name=f"Recent {n}", email="test@example.org", message="Later message")
        response = self.client.get(self.index, {"q": self.data["message"], "per": 5})
        self.assertEqual([row.pk for row in response.context["page"]], [self.inquiry.pk])
        self.assertEqual(response.context["page"].paginator.per_page, 5)
        self.assertEqual(len(mail.outbox), 0)

    def test_detail_resend_returns_to_same_detail_and_cannot_redirect_elsewhere(self):
        self.client.force_login(self.admin)
        url = reverse("inquiries:detail", args=[self.inquiry.pk])
        self.assertRedirects(self.client.post(self.retry, {"return_to": "detail"}), url)
        self.assertRedirects(self.client.post(self.retry, {"return_to": "https://example.org"}), self.index)
        self.assertEqual(len(mail.outbox), 1)

    def test_filters_and_order_apply_before_pagination_without_sending_email(self):
        self.client.force_login(self.admin)
        sent = FailedInquiry.objects.create(name="Aaron", email="aaron@example.org", message="Another message", sent_at=timezone.now())
        response = self.client.get(self.index, {"status": "sent", "q": "aaron", "order": "oldest"})
        self.assertEqual([row.pk for row in response.context["page"]], [sent.pk])
        self.assertIn("status=sent", response.context["keep"])
        response = self.client.get(self.index, {"status": "pending"})
        self.assertEqual([row.pk for row in response.context["page"]], [self.inquiry.pk])
        response = self.client.get(self.index, {"order": "name"})
        self.assertEqual([row.pk for row in response.context["page"]], [sent.pk, self.inquiry.pk])
        self.assertEqual(len(mail.outbox), 0)

    def test_invalid_recovery_filter_cannot_become_a_query_column(self):
        self.client.force_login(self.admin)
        response = self.client.get(self.index, {"order": "email__password"})
        self.assertEqual(response.context["page"].paginator.count, 0)
        self.assertContains(response, "Select a valid choice")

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
