"""Private Gmail configuration must validate input and avoid printing credentials."""
from io import StringIO
from unittest.mock import patch
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase


class GmailSetupTests(TestCase):
    def test_private_setup_writes_expected_keys_without_echoing_password(self):
        output = StringIO()
        with patch("inquiries.management.commands.configure_gmail.getpass", return_value="abcd efgh ijkl mnop"):
            with patch("inquiries.management.commands.configure_gmail.set_key") as save:
                call_command("configure_gmail", address="ckestate.b@gmail.com", stdout=output)
        values = {args[1]: args[2] for args, _ in save.call_args_list}
        self.assertEqual(values["EMAIL_HOST"], "smtp.gmail.com")
        self.assertEqual(values["EMAIL_HOST_PASSWORD"], "abcdefghijklmnop")
        self.assertEqual(values["OFFICE_EMAIL"], "ckestate.b@gmail.com")
        self.assertNotIn("abcdefghijklmnop", output.getvalue())

    def test_invalid_password_changes_nothing(self):
        with patch("inquiries.management.commands.configure_gmail.getpass", return_value="short"):
            with patch("inquiries.management.commands.configure_gmail.set_key") as save:
                with self.assertRaises(CommandError):
                    call_command("configure_gmail", stdout=StringIO())
                save.assert_not_called()

    def test_invalid_email_never_requests_password(self):
        with patch("inquiries.management.commands.configure_gmail.getpass") as prompt:
            with self.assertRaises(CommandError):
                call_command("configure_gmail", address="invalid", stdout=StringIO())
            prompt.assert_not_called()
