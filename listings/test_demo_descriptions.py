"""The small italic demo disclosure survives safe rich-text editing."""
from django.test import SimpleTestCase

from listings.demo_descriptions import DEMO_NOTE, DESCRIPTIONS, demo_description
from listings.forms import clean_rich_text


class DemoDescriptionTests(SimpleTestCase):
    def test_all_sample_disclosures_survive_sanitization(self):
        for address in DESCRIPTIONS:
            with self.subTest(address=address):
                html = clean_rich_text(demo_description(address))
                self.assertIn(f"<small><em>{DEMO_NOTE}</em></small>", html)

    def test_small_text_keeps_formatting_without_unsafe_attributes(self):
        cleaned = clean_rich_text('<p><small onclick="alert(1)" style="position:fixed"><em>Demo</em></small></p>')
        self.assertEqual(cleaned, "<p><small><em>Demo</em></small></p>")
