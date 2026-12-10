"""US-21 and US-22: the monthly search report counts completed searches only, for the month chosen."""
from datetime import datetime
from zoneinfo import ZoneInfo

from django.contrib.auth.models import Group, User
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from listings.models import Neighborhood, PriceRange, PropertyType
from reports.models import SearchLog

CHICAGO = ZoneInfo("America/Chicago")


def log(when, ptype=None, hood=None, band=None, done=True):
    row = SearchLog.objects.create(
        property_type=PropertyType.objects.filter(name=ptype).first() if ptype else None,
        neighborhood=Neighborhood.objects.filter(name=hood).first() if hood else None,
        price_range=PriceRange.objects.order_by("lower_value")[band] if band is not None else None,
        is_completed=done,
    )
    SearchLog.objects.filter(pk=row.pk).update(date_time=when)
    return row


class SearchReportTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_lookups", verbosity=0)
        admin = User.objects.create_user("janet", password="pw")
        admin.groups.add(Group.objects.create(name="Administrators"))
        cls.url = reverse("reports:searches")
        log(datetime(2026, 10, 3, 9, 0, tzinfo=CHICAGO), ptype="Ranch", hood="Benson", band=5)
        log(datetime(2026, 10, 3, 10, 0, tzinfo=CHICAGO), ptype="Ranch")
        log(datetime(2026, 10, 31, 23, 30, tzinfo=CHICAGO), hood="Downtown")
        log(datetime(2026, 10, 4, 9, 0, tzinfo=CHICAGO), ptype="Tudor", done=False)  # not completed
        log(datetime(2026, 11, 1, 0, 5, tzinfo=CHICAGO), ptype="Tudor", band=1)  # other month

    def setUp(self):
        self.client.login(username="janet", password="pw")

    def table(self, response, title):
        return dict(dict(response.context["tables"])[title])

    def test_visitors_and_anonymous_cannot_open_it(self):
        self.client.logout()
        self.assertEqual(self.client.get(self.url).status_code, 302)
        User.objects.create_user("visitor", password="pw")
        self.client.login(username="visitor", password="pw")
        self.assertNotEqual(self.client.get(self.url).status_code, 200)

    def test_month_choice_counts_only_that_months_completed_searches(self):
        response = self.client.get(self.url, {"month": "2026-10"})
        self.assertEqual(response.context["total"], 3)
        self.assertEqual(self.table(response, "Home type")["Ranch"], 2)
        self.assertEqual(self.table(response, "Home type")["Tudor"], 0)
        self.assertEqual(self.table(response, "Neighborhood")["Benson"], 1)
        self.assertEqual(self.table(response, "Neighborhood")["Downtown"], 1)
        november = self.client.get(self.url, {"month": "2026-11"})
        self.assertEqual(november.context["total"], 1)
        self.assertEqual(self.table(november, "Home type")["Tudor"], 1)

    def test_lists_every_row_including_zeros(self):
        response = self.client.get(self.url, {"month": "2026-10"})
        self.assertEqual(len(self.table(response, "Price range")), PriceRange.objects.count())
        self.assertEqual(PriceRange.objects.count(), 20)
        self.assertEqual(len(self.table(response, "Home type")), PropertyType.objects.count())
        self.assertEqual(len(self.table(response, "Neighborhood")), Neighborhood.objects.count())
        self.assertEqual(sum(self.table(response, "Price range").values()), 1)

    def test_searches_by_day_use_local_time(self):
        days = dict(self.client.get(self.url, {"month": "2026-10"}).context["per_day"])
        self.assertEqual(len(days), 31)
        self.assertEqual((days[3], days[31], days[4]), (2, 1, 0))

    def test_empty_month_and_bad_month_do_not_fail(self):
        empty = self.client.get(self.url, {"month": "2025-01"})
        self.assertEqual(empty.context["total"], 0)
        self.assertContains(empty, "No completed searches")
        self.assertEqual(self.client.get(self.url, {"month": "junk"}).status_code, 200)

    def test_month_list_offers_months_with_data(self):
        shown = [m.strftime("%Y-%m") for m in self.client.get(self.url).context["months"]]
        self.assertIn("2026-10", shown)
        self.assertIn("2026-11", shown)

    def test_csv_matches_the_month(self):
        response = self.client.get(self.url, {"month": "2026-10", "format": "csv"})
        self.assertEqual(response["Content-Type"], "text/csv; charset=utf-8")
        body = response.content.decode()
        self.assertIn("Completed searches,3", body)
        self.assertIn("Ranch,2", body)
        self.assertIn("2026-10-31,1", body)
        self.assertIn("search-report-2026-10.csv", response["Content-Disposition"])

    def test_month_navigation_crosses_year_and_keeps_empty_selection(self):
        response = self.client.get(self.url, {"month": "2025-01"})
        self.assertEqual(response.context["previous_month"].isoformat(), "2024-12-01")
        self.assertEqual(response.context["next_month"].isoformat(), "2025-02-01")
        self.assertIn(response.context["month"], response.context["months"])
        self.assertNotContains(response, "NaN")
        self.assertNotContains(response, "Infinity")

    def test_summary_filter_counts_do_not_double_count_the_total(self):
        response = self.client.get(self.url, {"month": "2026-10"})
        self.assertEqual(response.context["total"], 3)
        self.assertEqual(dict(response.context["filter_totals"]), {
            "Used home type": 2, "Used neighborhood": 2, "Used price range": 1,
        })
