"""Django email delivery through Brevo's HTTPS API, including free hosting."""

import json
from email.utils import parseaddr
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.core.mail.backends.base import BaseEmailBackend
from django.core.validators import validate_email
from django.utils.html import escape, urlize


class BrevoDeliveryError(RuntimeError):
    """A sanitized delivery error that contains no API key or visitor message."""


def mailbox(value):
    """Convert a Django address to Brevo's email/name object after validation."""
    name, address = parseaddr(value)
    validate_email(address)
    return {"email": address, **({"name": name} if name else {})}


class BrevoEmailBackend(BaseEmailBackend):
    """Send plain-text office inquiries using a server-side API key."""

    def send_messages(self, email_messages):
        """Return the accepted count; propagate failures so inquiries are retained."""
        sent = 0
        for message in email_messages or []:
            if not message.recipients():
                continue
            try:
                self._send(message)
            except Exception:
                if not self.fail_silently:
                    raise
            else:
                sent += 1
        return sent

    def _send(self, message):
        """Post one inquiry with a timeout and require Brevo's acceptance receipt."""
        key = settings.BREVO_API_KEY
        if not key:
            raise ImproperlyConfigured("Configure BREVO_API_KEY before sending office email.")
        if message.attachments or getattr(message, "alternatives", None):
            raise BrevoDeliveryError("This email backend supports plain-text messages only.")
        if len(message.reply_to) > 1:
            raise BrevoDeliveryError("Brevo requires a single Reply-To address.")
        payload = {
            "sender": mailbox(message.from_email),
            "subject": message.subject,
            "textContent": message.body,
            # Brevo's generated HTML can interpret angle-bracketed addresses as
            # tags. Supply an escaped HTML alternative and keep property links
            # clickable without allowing visitor text to become markup.
            "htmlContent": '<div style="white-space:pre-wrap">' + str(urlize(escape(message.body))) + "</div>",
        }
        for field in ("to", "cc", "bcc"):
            addresses = getattr(message, field)
            if addresses:
                payload[field] = [mailbox(address) for address in addresses]
        if message.reply_to:
            payload["replyTo"] = mailbox(message.reply_to[0])
        request = Request(
            "https://api.brevo.com/v3/smtp/email",
            data=json.dumps(payload).encode("utf-8"),
            headers={"api-key": key, "Content-Type": "application/json", "Accept": "application/json"},
            method="POST",
        )
        try:
            with urlopen(request, timeout=settings.EMAIL_TIMEOUT) as response:
                if response.status != 201:
                    raise BrevoDeliveryError("Brevo did not accept the email.")
                receipt = json.loads(response.read())
        except HTTPError as error:
            # Provider response bodies can repeat recipient/message data.
            raise BrevoDeliveryError(f"Brevo rejected the email (HTTP {error.code}).") from None
        except (URLError, TimeoutError, OSError):
            raise BrevoDeliveryError("Brevo could not be reached. Check email configuration.") from None
        except (ValueError, UnicodeError):
            raise BrevoDeliveryError("Brevo returned an invalid email receipt.") from None
        if not isinstance(receipt, dict) or not isinstance(receipt.get("messageId"), str) or not receipt["messageId"]:
            raise BrevoDeliveryError("Brevo returned no email acceptance receipt.")
