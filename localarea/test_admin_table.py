"""Management table queries apply to all entries before pagination."""
from django.contrib.auth.models import Group, User
from django.test import TestCase
from django.urls import reverse

from .models import LocalAreaCategory, LocalAreaEntry


class LocalAreaTableTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_user("table_admin")
        cls.admin.groups.add(Group.objects.get_or_create(name="Administrators")[0])
        cls.category = LocalAreaCategory.objects.create(name="Community")
        for n in range(16):
            LocalAreaEntry.objects.create(title=f"Resource {n:02d}", description=f"Description {n}",
                                          category=cls.category, editor=cls.admin, is_active=n % 2 == 0)

    def setUp(self):
        self.client.force_login(self.admin)
        self.url = reverse("localarea:list")

    def test_search_reaches_entries_beyond_the_first_page(self):
        response = self.client.get(self.url, {"q": "Description 15", "per": 5})
        self.assertEqual([row.title for row in response.context["page"]], ["Resource 15"])
        self.assertEqual(response.context["page"].paginator.per_page, 5)

    def test_filters_and_stable_sort_apply_to_the_complete_dataset(self):
        response = self.client.get(self.url, {"category": self.category.pk, "status": "active", "order": "title_desc", "per": 5})
        page = response.context["page"]
        self.assertEqual(page.paginator.count, 8)
        self.assertEqual([row.title for row in page], ["Resource 14", "Resource 12", "Resource 10", "Resource 08", "Resource 06"])
        self.assertIn("status=active", response.context["keep"])

    def test_invalid_sort_and_unbounded_page_sizes_are_rejected(self):
        response = self.client.get(self.url, {"order": "editor__password", "per": "99999"})
        self.assertEqual(response.context["page"].paginator.count, 0)
        self.assertTrue(response.context["form"].errors)

    def test_table_requires_an_administrator(self):
        self.client.logout()
        self.assertEqual(self.client.get(self.url).status_code, 302)
        self.client.force_login(User.objects.create_user("ordinary_visitor"))
        self.assertEqual(self.client.get(self.url).status_code, 403)
