from io import StringIO
from django.contrib.auth.models import Group, User
from django.core.management import call_command
from django.test import Client, TestCase
from unittest.mock import patch
from django.urls import reverse
from listings.models import Listing, ListingStatus, Neighborhood, PropertyType
from reports.models import AuditLog

class IndependentReadinessChecks(TestCase):

    @classmethod
    def setUpTestData(cls):
        call_command('seed_lookups', stdout=StringIO())
        cls.admin = User.objects.create_user('audit_admin')
        cls.admin.groups.add(Group.objects.create(name='Administrators'))
        cls.visitor = User.objects.create_user('audit_visitor')
        cls.home = Listing.objects.create(street_address='Audit fixture', city='Omaha', zip_code='68132', price=300000, bedrooms=3, bathrooms=2, square_feet=1500, property_type=PropertyType.objects.first(), neighborhood=Neighborhood.objects.first(), administrator=cls.admin, last_modified_by=cls.admin, current_status=ListingStatus.objects.get(name='Available'), description='Disposable audit test home', features=['Deck'])

    def setUp(self):
        self.url = reverse('listings_admin:set_featured', args=[self.home.pk])

    def test_anonymous_get_cannot_change_feature(self):
        self.client.get(self.url)
        self.home.refresh_from_db()
        self.assertFalse(self.home.is_featured)

    def test_anonymous_post_cannot_change_feature(self):
        self.client.post(self.url)
        self.home.refresh_from_db()
        self.assertFalse(self.home.is_featured)

    def test_nonadministrator_cannot_change_feature(self):
        self.client.force_login(self.visitor)
        self.client.post(self.url)
        self.home.refresh_from_db()
        self.assertFalse(self.home.is_featured)

    def test_admin_get_must_not_mutate(self):
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(self.url).status_code, 405)

    def test_hidden_home_cannot_be_featured(self):
        self.home.is_active = False
        self.home.save()
        self.client.force_login(self.admin)
        self.client.post(self.url)
        self.home.refresh_from_db()
        self.assertFalse(self.home.is_featured)

    def test_sold_home_cannot_be_featured(self):
        self.home.current_status = ListingStatus.objects.get(name='Sold')
        self.home.save()
        self.client.force_login(self.admin)
        self.client.post(self.url)
        self.home.refresh_from_db()
        self.assertFalse(self.home.is_featured)

    def test_feature_change_has_audit_record(self):
        self.client.force_login(self.admin)
        before = AuditLog.objects.count()
        self.client.post(self.url)
        self.assertGreater(AuditLog.objects.count(), before)

    def test_anonymous_get_cannot_remove_feature(self):
        self.home.is_featured = True
        self.home.save()
        self.client.get(reverse('listings_admin:remove_featured', args=[self.home.pk]))
        self.home.refresh_from_db()
        self.assertTrue(self.home.is_featured)

    def test_mobile_menu_contains_local_area_destination(self):
        import re
        html = self.client.get('/').content.decode()
        nav = re.search('<nav[^>]*aria-label="Mobile"[^>]*>(.*?)</nav>', html, re.S).group(1)
        self.assertIn('href="' + reverse('localarea:local_area') + '"', nav)

    def test_pending_home_cannot_be_featured(self):
        self.home.current_status = ListingStatus.objects.get(name='Pending')
        self.home.save()
        self.client.force_login(self.admin)
        self.assertEqual(self.client.post(self.url).status_code, 404)
        self.home.refresh_from_db()
        self.assertFalse(self.home.is_featured)

    def test_both_actions_require_role_post_and_csrf(self):
        self.client.force_login(self.visitor)
        remove = reverse('listings_admin:remove_featured', args=[self.home.pk])
        self.assertEqual(self.client.post(remove).status_code, 403)
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(remove).status_code, 405)
        protected = Client(enforce_csrf_checks=True)
        protected.force_login(self.admin)
        for url in (self.url, remove):
            self.assertEqual(protected.post(url).status_code, 403)

    def test_switch_updates_both_actors_and_records_both_changes(self):
        self.home.is_featured = True
        self.home.save()
        other = Listing.objects.get(pk=self.home.pk)
        other.pk = None
        other.street_address = 'Another test home'
        other.is_featured = False
        other.save()
        self.client.force_login(self.admin)
        url = reverse('listings_admin:set_featured', args=[other.pk])
        self.client.post(url)
        self.home.refresh_from_db()
        other.refresh_from_db()
        self.assertFalse(self.home.is_featured)
        self.assertTrue(other.is_featured)
        self.assertEqual(Listing.objects.filter(is_featured=True).count(), 1)
        self.assertEqual(other.last_modified_by, self.admin)
        self.assertTrue(AuditLog.objects.filter(action='featured_removed', entity_id=self.home.pk).exists())
        self.assertTrue(AuditLog.objects.filter(action='featured_set', entity_id=other.pk).exists())

    def test_audit_failure_rolls_back_the_feature_change(self):
        self.client.force_login(self.admin)
        with patch('listings.views_admin.record', side_effect=RuntimeError('audit unavailable')):
            with self.assertRaises(RuntimeError):
                self.client.post(self.url)
        self.home.refresh_from_db()
        self.assertFalse(self.home.is_featured)

    def test_repeated_selection_does_not_duplicate_audit(self):
        self.client.force_login(self.admin)
        self.client.post(self.url)
        self.client.post(self.url)
        self.assertEqual(AuditLog.objects.filter(action='featured_set').count(), 1)

    def test_admin_table_uses_a_stored_cover_photo(self):
        from listings.models import ListingPhoto
        ListingPhoto.objects.create(listing=self.home, display_order=1, image_file='listings/real-cover.jpg', alternative_text='Stored property exterior')
        self.client.force_login(self.admin)
        response = self.client.get(reverse('listings_admin:list'))
        self.assertContains(response, 'src="/media/listings/real-cover.jpg"')
        self.assertContains(response, 'alt="Stored property exterior"')
