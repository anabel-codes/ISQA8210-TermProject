from django.contrib.auth.models import Group, User
from django.test import TestCase
from django.urls import reverse

from .models import LocalAreaCategory, LocalAreaEntry

class LocalAreaAdminTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_user(
            "janet",
            password="Test-pass-456"
        )
        cls.admin.groups.add(
            Group.objects.get_or_create(
                name="Administrators"
            )[0]
        )

        cls.category = LocalAreaCategory.objects.create(
            name="Schools"
        )

    def setUp(self):
        self.client.login(
            username="janet",
            password="Test-pass-456"
        )

    def test_logged_out_user_is_redirected(self):
        self.client.logout()

        response = self.client.get(
            reverse("localarea:add")
        )

        self.assertEqual(response.status_code, 302)
        self.assertIn(
            reverse("accounts:login"),
            response.url
        )

    def test_admin_can_add_entry(self):
        response = self.client.post(
            reverse("localarea:add"),
            {
                "category": self.category.pk,
                "title": "Westside High School",
                "description": "One of Omaha's largest schools.",
                "web_link": "https://www.westside66.org",
                "is_active": True,
            }
        )

        self.assertRedirects(
            response,
            reverse("localarea:list")
        )

        self.assertTrue(
            LocalAreaEntry.objects.filter(
                title="Westside High School"
            ).exists()
        )

    def test_admin_can_edit_entry(self):
        entry = LocalAreaEntry.objects.create(
            category=self.category,
            title="Original Title",
            description="Original",
            editor=self.admin,
            is_active=True,
        )

        response = self.client.post(
            reverse(
                "localarea:edit",
                args=[entry.pk]
            ),
            {
                "category": self.category.pk,
                "title": "Updated Title",
                "description": "Updated Description",
                "web_link": "https://www.unomaha.edu/",
                "is_active": True,
            }
        )

        self.assertRedirects(
            response,
            reverse("localarea:list")
        )

        entry.refresh_from_db()

        self.assertEqual(
            entry.title,
            "Updated Title"
        )

    def test_admin_can_delete_entry(self):
        entry = LocalAreaEntry.objects.create(
            category=self.category,
            title="Delete Me",
            description="Test",
            editor=self.admin,
            is_active=True,
        )

        response = self.client.post(
            reverse(
                "localarea:delete_entry",
                args=[entry.pk]
            )
        )

        self.assertRedirects(
            response,
            reverse("localarea:list")
        )

        self.assertFalse(
            LocalAreaEntry.objects.filter(
                pk=entry.pk
            ).exists()
        )

class LocalAreaPublicTests(TestCase):

    def test_multiple_categories_keep_their_own_active_entries_in_order(self):
        """US-23: group links under the correct heading and exclude hidden resources."""
        leisure = LocalAreaCategory.objects.create(name="Things to do")
        community = LocalAreaCategory.objects.create(name="Community")
        for category, title, active in (
            (leisure, "Zoo", True), (leisure, "Museum", True),
            (community, "Library", True), (community, "Private resource", False),
        ):
            LocalAreaEntry.objects.create(category=category, title=title, description=title + " information",
                                          web_link="https://example.org/", editor=self.admin, is_active=active)
        response = self.client.get(reverse("localarea:local_area"))
        groups = list(response.context["categories"])
        self.assertEqual([group.name for group in groups], ["Community", "Schools", "Things to do"])
        self.assertEqual({group.name: [entry.title for entry in group.public_entries] for group in groups}, {
            "Community": ["Library"], "Schools": ["Visible Entry"], "Things to do": ["Museum", "Zoo"],
        })
        html = response.content.decode()
        community_section = html.split(f'id="area-{community.pk}"', 1)[1].split('</section>', 1)[0]
        leisure_section = html.split(f'id="area-{leisure.pk}"', 1)[1].split('</section>', 1)[0]
        self.assertIn("Library information", community_section)
        self.assertNotIn("Museum information", community_section)
        self.assertIn("Museum information", leisure_section)
        self.assertLess(leisure_section.index("Museum information"), leisure_section.index("Zoo information"))
        self.assertNotContains(response, "Private resource")

    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_user(
            "janet"
        )

        category = LocalAreaCategory.objects.create(
            name="Schools"
        )

        LocalAreaEntry.objects.create(
            category=category,
            title="Visible Entry",
            description="Shown",
            editor=cls.admin,
            is_active=True,
        )

        LocalAreaEntry.objects.create(
            category=category,
            title="Hidden Entry",
            description="Hidden",
            editor=cls.admin,
            is_active=False,
        )

    def test_public_page_hides_inactive_entries(self):
        response = self.client.get(
            reverse("localarea:local_area")
        )

        self.assertContains(
            response,
            "Visible Entry"
        )

        self.assertNotContains(
            response,
            "Hidden Entry"
        )

class HomeLocalAreaTeaserTests(TestCase):
    def test_home_teaser_never_exposes_inactive_entries(self):
        admin = User.objects.create_user("carlos")
        category = LocalAreaCategory.objects.create(name="Community")
        LocalAreaEntry.objects.create(category=category, title="Public resource", description="Published description", web_link="https://example.org/", editor=admin)
        LocalAreaEntry.objects.create(category=category, title="Private resource", description="Unpublished description", web_link="https://example.org/private", editor=admin, is_active=False)
        response = self.client.get("/")
        self.assertContains(response, "Public resource")
        self.assertNotContains(response, "Private resource")
        self.assertNotContains(response, "Unpublished description")
