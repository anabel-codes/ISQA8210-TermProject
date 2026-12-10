"""Privately configure Brevo delivery while keeping Gmail as the office inbox."""

from getpass import getpass

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.core.validators import validate_email
from dotenv import set_key

from siteprofile.models import SiteProfile


class Command(BaseCommand):
    help = "Enter a Brevo API key privately and save this checkout's ignored email settings."

    def add_arguments(self, parser):
        """Allow a verified sender to differ from the receiving office address."""
        parser.add_argument("--address", default="ckestate.b@gmail.com")
        parser.add_argument("--sender", help="Email address verified as a sender in Brevo; defaults to the office address.")

    def handle(self, *args, **options):
        """Validate input before writing settings; never print the API key."""
        address = options["address"].strip()
        sender = (options["sender"] or address).strip()
        try:
            validate_email(address)
            validate_email(sender)
        except ValidationError:
            raise CommandError("Enter full email addresses for the office and verified sender.")
        self.stdout.write("Use a Brevo API key after verifying the sender. Input is hidden; no Gmail password is needed.")
        key = getpass("Brevo API key: ").strip()
        if len(key) < 20 or any(character.isspace() for character in key):
            raise CommandError("The API key is incomplete or contains whitespace. Nothing was changed.")
        values = {
            "DJANGO_EMAIL_BACKEND": "inquiries.backends.BrevoEmailBackend",
            "BREVO_API_KEY": key,
            "DEFAULT_FROM_EMAIL": sender,
            "OFFICE_EMAIL": address,
        }
        for name, value in values.items():
            set_key(str(settings.BASE_DIR / ".env"), name, value)
        SiteProfile.objects.update(email=address)
        self.stdout.write(self.style.SUCCESS("Brevo settings saved privately. Restart the local server or reload the hosted app, then check delivery in the office inbox."))
