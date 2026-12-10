"""US-17 View Broker Profile and Contact Information."""

import io
import shutil
import tempfile
from pathlib import Path
from unittest.mock import patch

from django.conf import settings
from django.contrib.auth.models import Group, User
from django.core.files.storage import default_storage
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from reports.models import AuditLog

from .models import SiteProfile

ABOUT = reverse("public:about")
HOME = reverse("public:home")
PROFILE = reverse("listings_admin:profile")
LOGIN = reverse("accounts:login")


def image_file(name="portrait.png", size=(1200, 800), fmt="PNG"):
    """Build a small in-memory photo to upload."""
    buffer = io.BytesIO()
    Image.new("RGB", size, (120, 30, 40)).save(buffer, fmt)
    return SimpleUploadedFile(name, buffer.getvalue(), content_type=f"image/{fmt.lower()}")


class MediaMixin:
    """Keep uploaded portraits in a throwaway folder so tests never touch real media."""

    def setUp(self):
        super().setUp()
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        self.enterContext(override_settings(MEDIA_ROOT=folder))


class ProfileDataMixin:
    @classmethod
    def setUpTestData(cls):
        cls.carlos = User.objects.create_user("carlos", password="Test-pass-123", first_name="Carlos")
        cls.carlos.groups.add(Group.objects.get_or_create(name="Administrators")[0])

    def make_profile(self, **overrides):
        data = {
            "broker_name": "Carlos Kosala",
            "biography": "<p>Carlos has sold homes in Benson and Happy Hollow for many years.</p>",
            "office_address": "1234 Farnam Street, Omaha, NE 68102",
            "phone": "(402) 555-0100",
            "email": "carlos@ckrealestate.example",
            "website": "https://www.ckrealestate.example",
            "editor": self.carlos,
        }
        data.update(overrides)
        return SiteProfile.objects.create(**data)


class PublicProfilePageTests(MediaMixin, ProfileDataMixin, TestCase):
    def test_ac1_home_page_links_to_the_profile_page(self):
        html = self.client.get(HOME).content.decode()
        self.assertIn(f'href="{ABOUT}"', html)
        self.assertEqual(self.client.get(ABOUT).status_code, 200)

    def test_ac1_profile_shows_bio_photo_address_phone_website_and_email(self):
        profile = self.make_profile(portrait_image_file=image_file(size=(800, 800)))
        response = self.client.get(ABOUT)
        self.assertContains(response, "Carlos Kosala")
        self.assertContains(response, "Carlos has sold homes in Benson and Happy Hollow")
        self.assertContains(response, "1234 Farnam Street, Omaha, NE 68102")
        self.assertContains(response, "(402) 555-0100")
        self.assertContains(response, 'href="tel:4025550100"')
        self.assertContains(response, 'href="mailto:carlos@ckrealestate.example"')
        self.assertContains(response, 'href="https://www.ckrealestate.example"')
        self.assertContains(response, f'src="{profile.portrait_image_file.url}"')
        self.assertContains(response, 'alt="Portrait of Carlos Kosala"')

    def test_anonymous_visitors_can_open_the_page(self):
        self.make_profile()
        self.assertEqual(self.client.get(ABOUT).status_code, 200)

    def test_without_a_profile_the_page_shows_bracketed_placeholders(self):
        response = self.client.get(ABOUT)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "[Office address], Omaha, NE")
        self.assertContains(response, "[Office phone]")
        self.assertContains(response, "[Office email]")
        self.assertContains(response, "Portrait placeholder")

    def test_a_blank_website_hides_the_website_row(self):
        self.make_profile(website="")
        response = self.client.get(ABOUT)
        self.assertNotContains(response, 'data-copy-label="Website"')
        self.assertNotContains(response, "[Website]")

    def test_without_a_portrait_the_placeholder_picture_shows(self):
        self.make_profile()
        response = self.client.get(ABOUT)
        self.assertContains(response, "Portrait placeholder")
        self.assertNotContains(response, 'alt="Portrait of Carlos Kosala"')  # Decorative hero photos are separate from the broker portrait.

    def test_bio_is_cleaned_even_when_saved_around_the_form(self):
        self.make_profile(biography="<p>Safe text</p><script>alert(1)</script><strong>bold</strong>")
        html = self.client.get(ABOUT).content.decode()
        self.assertNotIn("<script>alert(1)", html)
        self.assertIn("<strong>bold</strong>", html)

    def test_plain_text_bio_is_wrapped_in_paragraphs(self):
        self.make_profile(biography="First paragraph about the office.\n\nSecond paragraph about the neighborhoods.")
        html = self.client.get(ABOUT).content.decode()
        self.assertIn("<p>First paragraph about the office.</p>", html)
        self.assertIn("<p>Second paragraph about the neighborhoods.</p>", html)

    def test_copy_buttons_carry_the_text_to_copy(self):
        self.make_profile()
        html = self.client.get(ABOUT).content.decode()
        self.assertIn('data-copy="(402) 555-0100"', html)
        self.assertIn('data-copy="carlos@ckrealestate.example"', html)

    def test_site_footer_uses_the_profile_contact_details(self):
        self.make_profile(phone="(402) 555-0188", email="office@ckrealestate.example")
        response = self.client.get(HOME)
        self.assertContains(response, "(402) 555-0188")
        self.assertContains(response, "office@ckrealestate.example")

    def test_the_site_keeps_one_profile_and_shows_the_first(self):
        first = self.make_profile()
        self.make_profile(broker_name="Second Row")
        self.assertEqual(SiteProfile.load(), first)
        self.assertContains(self.client.get(ABOUT), "Carlos Kosala")

    def test_nonfunctional_portrait_is_square_and_scales_to_any_width(self):
        """Phone and desktop: markup has width/height and the stylesheet keeps a square, fitted image."""
        self.make_profile(portrait_image_file=image_file(size=(800, 800)))
        html = self.client.get(ABOUT).content.decode()
        self.assertIn('width="800" height="800"', html)
        self.assertIn('class="ab-art portrait"', html)
        css = (Path(settings.BASE_DIR) / "static" / "css" / "ck.css").read_text(encoding="utf-8")
        self.assertIn(".ab-art.portrait{aspect-ratio:1/1", css)
        self.assertIn(".ab-art.portrait img{width:100%;height:100%;object-fit:cover", css)
        self.assertIn('name="viewport"', html)


class ProfileEditAccessTests(ProfileDataMixin, TestCase):
    def test_anonymous_request_redirects_to_login(self):
        self.assertRedirects(self.client.get(PROFILE), f"{LOGIN}?next={PROFILE}")

    def test_ordinary_user_is_refused(self):
        User.objects.create_user("visitor", password="Test-pass-789")
        self.client.login(username="visitor", password="Test-pass-789")
        self.assertEqual(self.client.get(PROFILE).status_code, 403)
        self.assertEqual(self.client.post(PROFILE, {}).status_code, 403)
        self.assertFalse(SiteProfile.objects.exists())

    def test_administrator_sees_the_form_and_the_menu_link(self):
        self.client.login(username="carlos", password="Test-pass-123")
        response = self.client.get(PROFILE)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="biography"')
        self.assertContains(response, 'type="file"')
        self.assertContains(response, f'href="{PROFILE}"')


class ProfileEditTests(MediaMixin, ProfileDataMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.client.login(username="carlos", password="Test-pass-123")

    def valid_data(self, **overrides):
        data = {
            "broker_name": "Carlos Kosala",
            "biography": "<p>Carlos has sold homes in Benson and Happy Hollow for many years.</p>",
            "office_address": "1234 Farnam Street, Omaha, NE 68102",
            "phone": "(402) 555-0100",
            "email": "carlos@ckrealestate.example",
            "website": "https://www.ckrealestate.example",
        }
        data.update(overrides)
        return data

    def test_task3_carlos_content_loads_through_the_admin_area(self):
        response = self.client.post(PROFILE, self.valid_data(portrait_image_file=image_file()))
        self.assertRedirects(response, PROFILE)
        profile = SiteProfile.objects.get()
        self.assertEqual(profile.broker_name, "Carlos Kosala")
        self.assertEqual(profile.office_address, "1234 Farnam Street, Omaha, NE 68102")
        self.assertEqual(profile.editor, self.carlos)
        self.assertTrue(profile.portrait_image_file.name.startswith("profile/"))
        self.assertContains(self.client.get(ABOUT), "Carlos has sold homes in Benson")

    def test_saving_is_recorded_in_the_activity_log(self):
        self.client.post(PROFILE, self.valid_data())
        row = AuditLog.objects.get(entity_name="SiteProfile", action="created")
        self.assertEqual(row.administrator, self.carlos)
        self.assertEqual(row.entity_id, SiteProfile.objects.get().pk)

    def test_second_save_updates_the_one_row_and_logs_what_changed(self):
        self.client.post(PROFILE, self.valid_data())
        self.client.post(PROFILE, self.valid_data(phone="(402) 555-0199"))
        self.assertEqual(SiteProfile.objects.count(), 1)
        self.assertEqual(SiteProfile.objects.get().phone, "(402) 555-0199")
        row = AuditLog.objects.get(entity_name="SiteProfile", action="updated")
        self.assertIn("phone", row.change_summary)
        self.assertNotIn("email", row.change_summary)

    def test_form_shows_the_stored_values_for_editing(self):
        self.client.post(PROFILE, self.valid_data())
        response = self.client.get(PROFILE)
        self.assertContains(response, "1234 Farnam Street, Omaha, NE 68102")
        self.assertContains(response, "carlos@ckrealestate.example")

    def test_required_fields_are_enforced(self):
        response = self.client.post(PROFILE, {})
        self.assertEqual(response.status_code, 200)
        for name in ("broker_name", "biography", "office_address", "phone", "email"):
            self.assertIn(name, response.context["form"].errors)
        self.assertFalse(SiteProfile.objects.exists())

    def test_website_is_optional(self):
        self.client.post(PROFILE, self.valid_data(website=""))
        self.assertEqual(SiteProfile.objects.get().website, "")

    def test_website_must_be_a_web_address(self):
        for bad in ("javascript:alert(1)", "ftp://files.example.com", "not a url"):
            with self.subTest(bad=bad):
                response = self.client.post(PROFILE, self.valid_data(website=bad))
                self.assertIn("website", response.context["form"].errors)
        self.assertFalse(SiteProfile.objects.exists())

    def test_website_without_a_scheme_gets_https(self):
        self.client.post(PROFILE, self.valid_data(website="www.ckrealestate.example"))
        self.assertEqual(SiteProfile.objects.get().website, "https://www.ckrealestate.example")

    def test_phone_needs_an_area_code_and_only_phone_characters(self):
        for bad in ("555-0100", "call me maybe", "(402) 555-01OO"):
            with self.subTest(bad=bad):
                response = self.client.post(PROFILE, self.valid_data(phone=bad))
                self.assertIn("phone", response.context["form"].errors)

    def test_invalid_email_is_rejected(self):
        response = self.client.post(PROFILE, self.valid_data(email="carlos-at-example"))
        self.assertIn("email", response.context["form"].errors)

    def test_short_bio_is_rejected(self):
        response = self.client.post(PROFILE, self.valid_data(biography="<p>Hi.</p>"))
        self.assertIn("biography", response.context["form"].errors)

    def test_long_bio_is_rejected(self):
        response = self.client.post(PROFILE, self.valid_data(biography="word " * 500))
        self.assertIn("biography", response.context["form"].errors)

    def test_bio_markup_is_cleaned_on_save(self):
        bio = "<p>Carlos has sold homes in Omaha for many years.</p><script>alert(1)</script><strong>Call him.</strong>"
        self.client.post(PROFILE, self.valid_data(biography=bio))
        saved = SiteProfile.objects.get().biography
        self.assertNotIn("<script", saved)
        self.assertIn("<strong>Call him.</strong>", saved)

    def test_failed_save_keeps_the_error_summary_and_the_typed_values(self):
        response = self.client.post(PROFILE, self.valid_data(phone="nope"))
        self.assertContains(response, "Fix 1 thing before saving")
        self.assertContains(response, 'value="carlos@ckrealestate.example"')


class PortraitUploadTests(MediaMixin, ProfileDataMixin, TestCase):
    def setUp(self):
        super().setUp()
        self.client.login(username="carlos", password="Test-pass-123")

    def valid_data(self, **overrides):
        data = {
            "broker_name": "Carlos Kosala",
            "biography": "<p>Carlos has sold homes in Benson and Happy Hollow for many years.</p>",
            "office_address": "1234 Farnam Street, Omaha, NE 68102",
            "phone": "(402) 555-0100",
            "email": "carlos@ckrealestate.example",
        }
        data.update(overrides)
        return data

    def stored_size(self):
        with default_storage.open(SiteProfile.objects.get().portrait_image_file.name) as stored:
            return Image.open(stored).size

    def test_wide_photo_is_cropped_to_a_square(self):
        self.client.post(PROFILE, self.valid_data(portrait_image_file=image_file(size=(1200, 800))))
        width, height = self.stored_size()
        self.assertEqual(width, height)
        self.assertEqual(width, 800)

    def test_tall_jpeg_is_cropped_to_a_square(self):
        self.client.post(PROFILE, self.valid_data(portrait_image_file=image_file("me.jpg", (500, 900), "JPEG")))
        self.assertEqual(self.stored_size(), (500, 500))

    def test_large_photo_is_shrunk_to_800_pixels(self):
        self.client.post(PROFILE, self.valid_data(portrait_image_file=image_file(size=(2400, 2400))))
        self.assertEqual(self.stored_size(), (800, 800))

    def test_tiny_photo_is_rejected(self):
        response = self.client.post(PROFILE, self.valid_data(portrait_image_file=image_file(size=(100, 100))))
        self.assertIn("portrait_image_file", response.context["form"].errors)
        self.assertFalse(SiteProfile.objects.exists())

    def test_file_that_is_not_a_photo_is_rejected(self):
        fake = SimpleUploadedFile("portrait.png", b"this is not an image", content_type="image/png")
        response = self.client.post(PROFILE, self.valid_data(portrait_image_file=fake))
        self.assertIn("portrait_image_file", response.context["form"].errors)
        self.assertFalse(SiteProfile.objects.exists())

    def test_only_jpeg_and_png_are_accepted(self):
        response = self.client.post(PROFILE, self.valid_data(portrait_image_file=image_file("me.gif", (400, 400), "GIF")))
        self.assertIn("portrait_image_file", response.context["form"].errors)

    def test_photo_over_five_megabytes_is_rejected(self):
        with patch("siteprofile.forms.PORTRAIT_MAX_BYTES", 100):
            response = self.client.post(PROFILE, self.valid_data(portrait_image_file=image_file()))
        self.assertIn("portrait_image_file", response.context["form"].errors)

    def test_saving_without_a_new_file_keeps_the_portrait(self):
        self.client.post(PROFILE, self.valid_data(portrait_image_file=image_file()))
        name = SiteProfile.objects.get().portrait_image_file.name
        self.client.post(PROFILE, self.valid_data(phone="(402) 555-0177"))
        self.assertEqual(SiteProfile.objects.get().portrait_image_file.name, name)
        self.assertTrue(default_storage.exists(name))

    def test_new_portrait_replaces_and_deletes_the_old_file(self):
        self.client.post(PROFILE, self.valid_data(portrait_image_file=image_file()))
        old = SiteProfile.objects.get().portrait_image_file.name
        self.client.post(PROFILE, self.valid_data(portrait_image_file=image_file()))
        new = SiteProfile.objects.get().portrait_image_file.name
        self.assertNotEqual(old, new)
        self.assertFalse(default_storage.exists(old))
        self.assertTrue(default_storage.exists(new))

    def test_remove_box_clears_the_portrait_and_deletes_the_file(self):
        self.client.post(PROFILE, self.valid_data(portrait_image_file=image_file()))
        old = SiteProfile.objects.get().portrait_image_file.name
        self.client.post(PROFILE, self.valid_data(remove_portrait="on"))
        self.assertFalse(SiteProfile.objects.get().portrait_image_file)
        self.assertFalse(default_storage.exists(old))
        self.assertContains(self.client.get(ABOUT), "Portrait placeholder")

    def test_rejected_save_keeps_the_stored_portrait(self):
        self.client.post(PROFILE, self.valid_data(portrait_image_file=image_file()))
        name = SiteProfile.objects.get().portrait_image_file.name
        self.client.post(PROFILE, self.valid_data(phone="nope", portrait_image_file=image_file()))
        self.assertEqual(SiteProfile.objects.get().portrait_image_file.name, name)
        self.assertTrue(default_storage.exists(name))


class DjangoAdminSingletonTests(ProfileDataMixin, TestCase):
    def test_team_admin_cannot_add_a_second_profile(self):
        User.objects.create_superuser("team", password="Test-pass-999")
        self.client.login(username="team", password="Test-pass-999")
        add = reverse("admin:siteprofile_siteprofile_add")
        self.assertEqual(self.client.get(add).status_code, 200)
        self.make_profile()
        self.assertEqual(self.client.get(add).status_code, 403)
