"""Broker profile form for /manage/profile/ (US-17).

The browser helps (admin.js turns the bio box into the rich-text editor), but this
form is what decides what gets saved. The portrait is checked, cropped to a square
and shrunk here so the public page can show it at any width without distortion.
"""

import io
import re

from django import forms
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import UploadedFile
from PIL import Image, ImageOps

from listings.forms import clean_rich_text, plain_length

from .models import SiteProfile

PORTRAIT_MAX_BYTES = 5 * 1024 * 1024
PORTRAIT_MIN_SIDE = 200
PORTRAIT_SIDE = 800
PORTRAIT_FORMATS = {"JPEG", "PNG"}
BIO_MIN = 40
BIO_MAX = 2000
PHONE_RE = re.compile(r"^[\d\s().+\-]+$")

REQUIRED = {
    "broker_name": "Enter the broker's name, for example Carlos Kosala.",
    "biography": "Write a short bio (40 characters or more).",
    "office_address": "Enter the office address.",
    "phone": "Enter the office phone number.",
    "email": "Enter the office email address.",
}


def clean_biography_html(raw):
    """Keep only the formatting the editor offers and wrap plain text in paragraphs.

    The public page calls this too, so a bio saved through /django-admin/ is cleaned
    before it is shown, not just one saved through the profile form.
    """
    html = clean_rich_text(raw)
    if "<" not in html:  # plain text from a browser without the editor
        paragraphs = [p.strip() for p in html.split("\n\n") if p.strip()]
        html = "".join(f"<p>{p}</p>" for p in paragraphs)
    return html


def square_portrait(upload):
    """Return a ContentFile holding the upload cropped to a square, at most 800 px, as JPEG."""
    upload.seek(0)
    try:
        with Image.open(upload) as opened:
            image = ImageOps.exif_transpose(opened)
            if min(image.size) < PORTRAIT_MIN_SIDE:
                raise forms.ValidationError(
                    f"The portrait is too small. Use a photo at least {PORTRAIT_MIN_SIDE} pixels wide and tall."
                )
            # Flatten transparency onto white so a PNG cutout does not turn black.
            rgba = image.convert("RGBA")
            flat = Image.new("RGB", rgba.size, "white")
            flat.paste(rgba, mask=rgba.getchannel("A"))
    except forms.ValidationError:
        raise
    except (OSError, ValueError, Image.DecompressionBombError):
        raise forms.ValidationError("That file could not be read as a photo. Try a JPEG or PNG.")
    width, height = flat.size
    side = min(width, height)
    left = (width - side) // 2
    top = int((height - side) * 0.3)  # keep a little more headroom than legroom for a head-and-shoulders shot
    square = flat.crop((left, top, left + side, top + side))
    if side > PORTRAIT_SIDE:
        square = square.resize((PORTRAIT_SIDE, PORTRAIT_SIDE), Image.LANCZOS)
    buffer = io.BytesIO()
    square.save(buffer, format="JPEG", quality=85, optimize=True)
    return ContentFile(buffer.getvalue(), name="portrait.jpg")


class SiteProfileForm(forms.ModelForm):
    portrait_image_file = forms.ImageField(
        label="Portrait",
        required=False,
        widget=forms.FileInput(attrs={"accept": "image/jpeg,image/png"}),
    )
    remove_portrait = forms.BooleanField(label="Remove the portrait", required=False)
    website = forms.URLField(label="Website", required=False, max_length=255, assume_scheme="https")

    class Meta:
        model = SiteProfile
        fields = [
            "broker_name",
            "biography",
            "portrait_image_file",
            "office_address",
            "phone",
            "website",
            "email",
        ]
        labels = {
            "broker_name": "Broker name",
            "biography": "Bio",
            "office_address": "Office address",
            "phone": "Phone",
            "email": "Email",
        }
        widgets = {"biography": forms.Textarea(attrs={"rows": 8})}

    def __init__(self, *args, **kwargs):
        """Set the required-field messages shown next to each input."""
        super().__init__(*args, **kwargs)
        for name, message in REQUIRED.items():
            self.fields[name].error_messages["required"] = message

    def clean_broker_name(self):
        """Collapse extra spaces and reject a name too short to be a name."""
        value = " ".join(self.cleaned_data["broker_name"].split())
        if len(value) < 2:
            raise forms.ValidationError(REQUIRED["broker_name"])
        return value

    def clean_biography(self):
        """Sanitize the rich text and require enough visible words to be a real bio."""
        html = clean_biography_html(self.cleaned_data.get("biography"))
        length = plain_length(html)
        if length < BIO_MIN:
            raise forms.ValidationError("Write at least 40 characters so visitors get a feel for who Carlos is.")
        if length > BIO_MAX:
            raise forms.ValidationError("Keep the bio to 2,000 characters or fewer.")
        return html

    def clean_office_address(self):
        """Collapse extra spaces and reject an address too short to find."""
        value = " ".join(self.cleaned_data["office_address"].split())
        if len(value) < 8:
            raise forms.ValidationError("Enter the full address, like 1234 Farnam Street, Omaha, NE 68102.")
        return value

    def clean_phone(self):
        """Accept the usual ways of writing a US number, with at least ten digits."""
        value = " ".join(self.cleaned_data["phone"].split())
        digits = re.sub(r"\D", "", value)
        if not PHONE_RE.match(value) or not 10 <= len(digits) <= 15:
            raise forms.ValidationError("Enter a phone number with the area code, like (402) 555-0100.")
        return value

    def clean_website(self):
        """Allow only web addresses, since the public page links to this value."""
        value = self.cleaned_data.get("website") or ""
        if value and not value.lower().startswith(("http://", "https://")):
            raise forms.ValidationError("Enter a web address that starts with https://")
        return value

    def clean_portrait_image_file(self):
        """Check a new upload, then store it as a square JPEG; leave an existing portrait alone."""
        value = self.cleaned_data.get("portrait_image_file")
        if not isinstance(value, UploadedFile):
            return value  # nothing uploaded: keep what is there
        if value.size > PORTRAIT_MAX_BYTES:
            raise forms.ValidationError("The portrait must be 5 MB or smaller.")
        if getattr(getattr(value, "image", None), "format", None) not in PORTRAIT_FORMATS:
            raise forms.ValidationError("Use a JPEG or PNG photo.")
        return square_portrait(value)

    def clean(self):
        """A new upload wins over the remove box; otherwise the box clears the stored portrait."""
        data = super().clean()
        if data.get("remove_portrait") and not isinstance(data.get("portrait_image_file"), ContentFile):
            data["portrait_image_file"] = False  # Django clears a file field when it gets a false value
        return data
