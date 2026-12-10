"""Public navigation follows the session and logs out through the protected POST route."""
from django.contrib.auth.models import Group, User
from django.test import Client, TestCase
from django.urls import reverse


class PublicAccountMenuTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user("public_menu_admin")
        self.admin.groups.add(Group.objects.get_or_create(name="Administrators")[0])

    def test_account_menu_and_footer_follow_sign_in_state_across_public_pages(self):
        for name in ("public:home", "public:listing_list", "public:about"):
            with self.subTest(page=name):
                url = reverse(name)
                self.client.logout()
                response = self.client.get(url)
                self.assertNotContains(response, 'id="publicAccount"')
                self.assertContains(response, f'href="{reverse("accounts:login")}"')
                self.assertIn('class="broker-name"', response.content.decode().split('</header>')[0])
                self.client.force_login(self.admin)
                response = self.client.get(url)
                self.assertContains(response, 'id="publicAccount"')
                self.assertContains(response, f'href="{reverse("listings_admin:list")}"')
                self.assertNotContains(response, f'href="{reverse("accounts:login")}"')
                html = response.content.decode()
                self.assertNotIn('class="broker-name"', html.split('</header>')[0])
                self.assertLess(html.index('id="publicAccount"'), html.index('id="themeBtn"'))

    def test_logout_requires_csrf_post_and_removes_public_account_menu(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.admin)
        response = client.get(reverse("public:home"))
        self.assertContains(response, 'name="csrfmiddlewaretoken"')
        self.assertEqual(client.get(reverse("accounts:logout")).status_code, 405)
        self.assertEqual(client.post(reverse("accounts:logout")).status_code, 403)
        token = client.cookies["csrftoken"].value
        self.assertEqual(client.post(reverse("accounts:logout"), HTTP_X_CSRFTOKEN=token).status_code, 302)
        response = client.get(reverse("public:home"))
        self.assertNotContains(response, 'id="publicAccount"')
        self.assertContains(response, f'href="{reverse("accounts:login")}"')
