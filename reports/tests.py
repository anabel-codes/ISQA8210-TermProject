import csv
from datetime import datetime, time, timedelta
from io import StringIO
from zoneinfo import ZoneInfo

from django.contrib.auth.models import Group, User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .audit import record
from .models import AuditLog
from listings.test_utils import IsolatedPhotoStorage, photo_uploads


class ActivityTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_user("janet", first_name="Janet", last_name="Jones")
        cls.other = User.objects.create_user("carlos", first_name="Carlos")
        group = Group.objects.create(name="Administrators")
        cls.admin.groups.add(group)
        cls.other.groups.add(group)
        cls.outsider = User.objects.create_user("visitor")
        cls.url = reverse("reports:activity")
        cls.price = record(cls.admin, "price_changed", "Listing", 42, "$399,999.00 to $400,000.00")
        cls.created = record(cls.other, "created", "Listing", 43, "Added another home")
        cls.hidden = record(cls.other, "hidden", "Listing", 42, "Hid this home")
        cls.session = record(cls.other, "logout", "Administrator", cls.other.pk, "Carlos logged out")
        yesterday = timezone.localdate() - timedelta(days=1)
        AuditLog.objects.filter(pk=cls.hidden.pk).update(
            date_time=datetime.combine(yesterday, time(23, 59), ZoneInfo("America/Chicago")),
        )

    def setUp(self):
        self.client.force_login(self.admin)

    def ids(self, params):
        response = self.client.get(self.url, params)
        self.assertEqual(response.status_code, 200)
        return {row.pk for row in response.context["page"]}

    def test_attribution_details_and_read_only_history(self):
        before = list(AuditLog.objects.values().order_by("pk"))
        response = self.client.get(self.url, {"listing": 42})
        self.assertContains(response, "Janet Jones (janet)")
        self.assertContains(response, "price_changed")
        self.assertContains(response, "Listing #42")
        self.assertContains(response, "$399,999.00 to $400,000.00")
        self.assertEqual({row.pk for row in response.context["page"]}, {self.price.pk, self.hidden.pk})
        self.assertEqual(self.client.post(self.url, {"action": "delete"}).status_code, 405)
        self.assertEqual(list(AuditLog.objects.values().order_by("pk")), before)
        self.assertIn("no-store", response.headers["Cache-Control"])

    def test_administrator_action_search_and_listing_filters_combine(self):
        self.assertEqual(self.ids({"administrator": self.admin.pk, "action": "price_changed", "q": "400,000", "listing": 42}), {self.price.pk})
        self.assertEqual(self.ids({"q": "Jones", "listing": 42}), {self.price.pk})
        self.assertEqual(self.ids({"action": "sessions", "administrator": self.other.pk}), {self.session.pk})
        self.assertEqual(self.ids({"listing": 43}), {self.created.pk})

    def test_ordering_is_applied_before_pagination_and_preserved_in_export(self):
        response = self.client.get(self.url, {"order": "oldest", "per": 5})
        expected = list(AuditLog.objects.order_by("date_time", "pk").values_list("pk", flat=True))
        self.assertEqual([event.pk for event in response.context["page"]], expected)
        self.assertIn("order=oldest", response.context["keep"])
        response = self.client.get(self.url, {"order": "action", "format": "csv"})
        actions = [row[2] for row in list(csv.reader(StringIO(response.content.decode())))[1:]]
        self.assertEqual(actions, sorted(actions))
        self.assertEqual(self.ids({"order": "not_a_column"}), set())

    def test_date_presets_and_inclusive_custom_range_in_local_timezone(self):
        today = timezone.localdate()
        yesterday = today - timedelta(days=1)
        self.assertNotIn(self.hidden.pk, self.ids({"when": "today"}))
        for preset in ("7", "30"):
            self.assertIn(self.hidden.pk, self.ids({"when": preset}))
        month_ids = self.ids({"when": "month"})
        self.assertEqual(self.hidden.pk in month_ids, yesterday.month == today.month)
        self.assertEqual(self.ids({"when": "range", "start": yesterday, "end": yesterday}), {self.hidden.pk})
        old_date = today - timedelta(days=30)
        AuditLog.objects.filter(pk=self.hidden.pk).update(date_time=datetime.combine(old_date, time(12), ZoneInfo("America/Chicago")))
        self.assertNotIn(self.hidden.pk, self.ids({"when": "30"}))

    def test_invalid_filters_show_errors_and_do_not_export_everything(self):
        for params in ({"administrator": "bad"}, {"action": "bad"}, {"listing": "bad"},
                       {"when": "range"}, {"when": "range", "start": "2026-02-02", "end": "2026-02-01"}):
            with self.subTest(params=params):
                response = self.client.get(self.url, params)
                self.assertTrue(response.context["form"].errors)
                self.assertEqual(response.context["page"].paginator.count, 0)
                self.assertEqual(self.client.get(self.url, {**params, "format": "csv"}).status_code, 400)

    def test_csv_uses_all_filtered_rows_and_not_just_current_page(self):
        for i in range(12):
            record(self.admin, "price_changed", "Listing", 42, f'Price edit {i}, with "quotes"\nand newline')
        params = {"listing": 42, "action": "price_changed", "administrator": self.admin.pk, "q": "Price edit", "per": 5}
        first = self.client.get(self.url, params)
        self.assertEqual(len(first.context["page"]), 5)
        self.assertContains(first, "page=2")
        response = self.client.get(self.url, {**params, "page": 2, "format": "csv"})
        self.assertEqual(response["Content-Type"], "text/csv; charset=utf-8")
        self.assertIn('attachment;', response["Content-Disposition"])
        rows = list(csv.reader(StringIO(response.content.decode())))
        self.assertEqual(len(rows), 13)
        self.assertEqual(rows[0], ["When (America/Chicago)", "Who", "Action", "Item", "What changed"])
        self.assertTrue(all(row[1] == "Janet Jones (janet)" and row[2] == "price_changed" for row in rows[1:]))
        self.assertIn('with "quotes"\nand newline', rows[1][4])
        self.assertEqual({row[3] for row in rows[1:]}, {"Listing #42"})

    def test_csv_date_filter_and_spreadsheet_text(self):
        record(self.admin, "created", "Listing", 44, '=HYPERLINK("example")')
        today = timezone.localdate()
        response = self.client.get(self.url, {"format": "csv", "when": "range", "start": today, "end": today})
        rows = list(csv.reader(StringIO(response.content.decode())))
        self.assertFalse(any(row[2] == "hidden" for row in rows[1:]))
        self.assertTrue(any(row[4].startswith("'=") for row in rows[1:]))

    def test_access_control_for_html_csv_and_listing_history(self):
        self.client.logout()
        for params in ({}, {"format": "csv"}, {"listing": 42}):
            self.assertEqual(self.client.get(self.url, params).status_code, 302)
        self.client.force_login(self.outsider)
        for params in ({}, {"format": "csv"}, {"listing": 42}):
            self.assertEqual(self.client.get(self.url, params).status_code, 403)


class ActivityLifecycleTests(IsolatedPhotoStorage, TestCase):
    def test_real_listing_and_session_events_are_attributed_and_visible(self):
        from django.core.management import call_command
        from listings.models import Listing, ListingStatus, Neighborhood, PropertyType

        call_command("seed_lookups", stdout=StringIO())
        admin = User.objects.create_user("editor", password="Test-pass-123")
        admin.groups.add(Group.objects.create(name="Administrators"))
        self.client.post(reverse("accounts:login"), {"username": "editor", "password": "Test-pass-123"})
        response = self.client.post(reverse("listings_admin:create"), {
            "street_address": "4812 Underwood Avenue", "city": "Omaha", "zip_code": "68132", "price": "399999",
            "property_type": PropertyType.objects.first().pk,
            "neighborhood": Neighborhood.objects.first().pk,
            "bedrooms": 3, "bathrooms": 2, "square_feet": 1600,
            "description": "A lovely family home with original woodwork and a spacious garden.",
            "features": "Fireplace",
            **photo_uploads(),
        })
        self.assertEqual(response.status_code, 302)
        listing = Listing.objects.get()
        requests = [
            ("price", {"price": "400000"}),
            ("status", {"status": ListingStatus.objects.get(name=ListingStatus.SOLD).pk, "date_sold": timezone.localdate()}),
            ("hide", {}), ("reactivate", {}),
        ]
        for action, data in requests:
            self.assertEqual(self.client.post(reverse(f"listings_admin:{action}", args=[listing.pk]), data).status_code, 302)
        self.client.post(reverse("accounts:logout"))
        events = AuditLog.objects.order_by("pk")
        expected = ["login", "created", "photos_saved", "price_changed", "status_changed", "hidden", "reactivated", "logout"]
        self.assertEqual(list(events.values_list("action", flat=True)), expected)
        self.assertEqual(set(events.values_list("administrator_id", flat=True)), {admin.pk})
        self.client.force_login(admin)
        response = self.client.get(reverse("reports:activity"), {"per": 25})
        for action in expected:
            self.assertContains(response, action)
        history = self.client.get(reverse("reports:activity"), {"listing": listing.pk})
        self.assertEqual(history.context["page"].paginator.count, 6)
        self.assertContains(history, listing.street_address)
        for event in history.context["page"]:
            self.assertEqual(event.entity_id, listing.pk)
            self.assertEqual(event.administrator, admin)
