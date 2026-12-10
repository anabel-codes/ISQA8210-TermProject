"""Configure this checkout's Gmail settings without echoing the app password."""
from getpass import getpass
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from dotenv import set_key
from siteprofile.models import SiteProfile


class Command(BaseCommand):
    help = "Privately enter a Gmail app password into this checkout's ignored .env file."

    def add_arguments(self, parser):
        """Accept the office address while keeping credentials out of command arguments."""
        parser.add_argument("--address", default="ckestate.b@gmail.com")

    def handle(self, *args, **options):
        """Validate private input, update environment settings and synchronize the office address."""
        address = options["address"].strip()
        try:
            validate_email(address)
        except ValidationError:
            raise CommandError("Enter the full Gmail address.")
        if not address.lower().endswith("@gmail.com"):
            raise CommandError("This command is for the project's Gmail account.")
        self.stdout.write("Enter the 16-character Gmail app password. Input is hidden; do not use the account password.")
        password = getpass("Gmail app password: ").replace(" ", "")
        if len(password) != 16 or not password.isalpha():
            raise CommandError("Expected a 16-letter Google app password. Nothing was changed.")
        values = {
            "DJANGO_EMAIL_BACKEND": "django.core.mail.backends.smtp.EmailBackend",
            "EMAIL_HOST": "smtp.gmail.com", "EMAIL_PORT": "587", "EMAIL_USE_TLS": "1",
            "EMAIL_HOST_USER": address, "EMAIL_HOST_PASSWORD": password, "OFFICE_EMAIL": address,
        }
        for key, value in values.items():
            set_key(str(settings.BASE_DIR / ".env"), key, value)
        SiteProfile.objects.update(email=address)
        self.stdout.write(self.style.SUCCESS("Gmail settings saved privately. Restart the local server or reload the hosted app before testing email."))
