"""Admin form for adding a listing (US-03). Photos come with US-04.

Validation rules follow BLUEPRINT section 13, US-03. The browser checks the same
rules first (static/js/admin.js), but this form is what decides.
"""

import datetime
import re
from decimal import Decimal, InvalidOperation

import nh3
from django import forms
from django.utils import timezone
from django.utils.html import strip_tags

from . import photos
from .models import Listing, ListingStatus

ZIP_RE = re.compile(r"^\d{5}$")
CITY_RE = re.compile(r"^[A-Za-z][A-Za-z .'-]*$")
RICH_TAGS = {"p", "br", "strong", "em", "b", "i", "u", "ol", "ul", "li", "a", "small"}
RICH_ATTRS = {"a": {"href"}}
FEATURE_SEPARATOR = ";"
REQUIRED = {
    "street_address": "Enter the street address, for example 4812 Underwood Avenue.",
    "city": "Enter the city, for example Omaha, Millard or Papillion.",
    "neighborhood": "Pick the neighborhood.",
    "zip_code": "Enter the five-digit ZIP code.",
    "property_type": "Pick the home type.",
    "bedrooms": "Enter the number of bedrooms, from 0 to 20.",
    "bathrooms": "Enter bathrooms in halves, for example 2 or 2.5.",
    "square_feet": "Enter the finished square feet, at least 100.",
    "features": "Add at least one feature, for example Fireplace or Fenced backyard.",
    "price": "Enter the asking price, at least $1,000.",
    "description": "Write at least a few sentences (40 characters or more).",
}


def clean_rich_text(html):
    """Keep only the formatting the editor offers (D12). Links open safely."""
    return nh3.clean(html or "", tags=RICH_TAGS, attributes=RICH_ATTRS, link_rel="noopener noreferrer")


def plain_length(html):
    """Count visible description characters after stripping markup and collapsing whitespace."""
    return len(" ".join(strip_tags(html or "").split()))


def clean_listing_price(raw):
    """Validate and normalize asking prices for creation and price changes."""
    raw = (raw or "").replace(",", "").replace("$", "").strip()
    try:
        value = Decimal(raw)
    except InvalidOperation:
        raise forms.ValidationError("Enter the price as a number, like 425,000.")
    if not value.is_finite():
        raise forms.ValidationError("Enter the price as a number, like 425,000.")
    if value < 1000:
        raise forms.ValidationError("Enter the asking price, at least $1,000.")
    if value > 50_000_000:
        raise forms.ValidationError("That price looks too high. Check the number of zeros.")
    return value.quantize(Decimal("1"))


class ListingForm(forms.ModelForm):
    price = forms.CharField(label="Price", help_text="Commas are fine, for example 425,000.")
    features = forms.CharField(
        label="Features",
        help_text="Separate features with a semicolon, for example: Fireplace; Fenced backyard.",
    )

    class Meta:
        model = Listing
        fields = [
            "street_address",
            "city",
            "neighborhood",
            "zip_code",
            "property_type",
            "bedrooms",
            "bathrooms",
            "square_feet",
            "lot_size",
            "year_built",
            "garage_spaces",
            "features",
            "price",
            "description",
        ]
        labels = {
            "street_address": "Street address",
            "city": "City",
            "zip_code": "ZIP code",
            "property_type": "Home type",
            "square_feet": "Finished size",
            "lot_size": "Lot size",
            "garage_spaces": "Garage spaces",
            "year_built": "Year built",
        }
        widgets = {
            "description": forms.Textarea(attrs={"rows": 8}),
        }

    def __init__(self, *args, **kwargs):
        """Set lookup prompts, optional garage defaults, and the listing form validation messages."""
        super().__init__(*args, **kwargs)
        self.fields["neighborhood"].empty_label = "Pick a neighborhood"
        self.fields["property_type"].empty_label = "Pick a home type"
        self.fields["garage_spaces"].initial = 0
        self.fields["garage_spaces"].required = False
        for name, message in REQUIRED.items():
            self.fields[name].error_messages["required"] = message
        if isinstance(self.initial.get("features"), list):
            self.initial["features"] = f"{FEATURE_SEPARATOR} ".join(self.initial["features"])

    def clean_street_address(self):
        """Normalize whitespace and reject addresses shorter than five characters."""
        value = " ".join(self.cleaned_data["street_address"].split())
        if len(value) < 5:
            raise forms.ValidationError("Enter the full street address, like 4812 Underwood Avenue.")
        return value

    def clean_city(self):
        """Normalize whitespace and accept a Nebraska city name such as Omaha, Millard or Papillion."""
        value = " ".join((self.cleaned_data.get("city") or "").split())
        if not 2 <= len(value) <= 60 or not CITY_RE.match(value):
            raise forms.ValidationError("Enter the city name using letters only, like Papillion.")
        return value

    def clean_price(self):
        """Parse a finite asking price from $1,000 to $50,000,000 and round to whole dollars."""
        return clean_listing_price(self.cleaned_data.get("price"))

    def clean_zip_code(self):
        """Require a five-digit ZIP code."""
        value = self.cleaned_data["zip_code"].strip()
        if not ZIP_RE.match(value):
            raise forms.ValidationError("Use 5 digits, like 68132.")
        return value

    def clean_bedrooms(self):
        """Keep the model field nonnegative and limit bedrooms to twenty."""
        value = self.cleaned_data["bedrooms"]
        if value is not None and value > 20:
            raise forms.ValidationError("Enter 0 to 20 bedrooms.")
        return value

    def clean_bathrooms(self):
        """Accept zero to twenty bathrooms in whole or half-bath increments."""
        value = self.cleaned_data["bathrooms"]
        if value is not None and ((value * 2) % 1 != 0 or not 0 <= value <= 20):
            raise forms.ValidationError("Use whole or half baths, like 2 or 2.5.")
        return value

    def clean_square_feet(self):
        """Reject finished floor areas below one hundred square feet."""
        value = self.cleaned_data["square_feet"]
        if value is not None and value < 100:
            raise forms.ValidationError("Enter the finished size, at least 100 sqft.")
        return value

    def clean_lot_size(self):
        """Accept an optional lot area of at least one hundred square feet."""
        value = self.cleaned_data.get("lot_size")
        if value is not None and value < 100:
            raise forms.ValidationError("Enter the lot size in square feet, or leave it blank.")
        return value

    def clean_year_built(self):
        """Accept an optional year between 1800 and the current calendar year."""
        value = self.cleaned_data.get("year_built")
        this_year = datetime.date.today().year
        if value is not None and not (1800 <= value <= this_year):
            raise forms.ValidationError(f"Enter a year between 1800 and {this_year}, or leave it blank.")
        return value

    def clean_garage_spaces(self):
        """Treat an omitted garage as zero spaces and reject more than ten."""
        value = self.cleaned_data.get("garage_spaces")
        if value is None:
            return 0
        if value > 10:
            raise forms.ValidationError("Enter 0 to 10 garage spaces.")
        return value

    def clean_features(self):
        """Normalize and deduplicate semicolon-separated features, enforcing count and length limits."""
        raw = self.cleaned_data.get("features") or ""
        items, seen = [], set()
        for part in raw.replace("\n", FEATURE_SEPARATOR).split(FEATURE_SEPARATOR):
            item = " ".join(part.split())
            if item and item.lower() not in seen:
                seen.add(item.lower())
                items.append(item)
        if not items:
            raise forms.ValidationError("Add at least one feature, like Fireplace.")
        if len(items) > 20:
            raise forms.ValidationError("Keep it to 20 features or fewer.")
        bad = [i for i in items if not 2 <= len(i) <= 60]
        if bad:
            raise forms.ValidationError("Each feature needs 2 to 60 characters.")
        return items

    def clean_description(self):
        """Sanitize rich text, wrap plain paragraphs, and require forty visible characters."""
        html = clean_rich_text(self.cleaned_data.get("description"))
        if "<" not in html:  # plain text from a browser without the editor
            paragraphs = [p.strip() for p in html.split("\n\n") if p.strip()]
            html = "".join(f"<p>{p}</p>" for p in paragraphs)
        if plain_length(html) < 40:
            raise forms.ValidationError("Write at least 40 characters so buyers know what the house is like.")
        return html

class ListingStatusForm(forms.Form):
    status = forms.ModelChoiceField(
        queryset=ListingStatus.objects.filter(
            name__in=(ListingStatus.AVAILABLE, ListingStatus.PENDING, ListingStatus.SOLD)
        ).order_by("pk"),
        empty_label=None,
    )
    date_sold = forms.DateField(
        required=False,
        widget=forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
        help_text="Use today or an earlier date.",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["date_sold"].widget.attrs["max"] = timezone.localdate().isoformat()

    def clean(self):
        cleaned = super().clean()
        status = cleaned.get("status")
        if status is None:
            return cleaned
        if status.name != ListingStatus.SOLD:
            cleaned["date_sold"] = None
        elif "date_sold" not in self.errors:
            date_sold = cleaned.get("date_sold")
            if date_sold is None:
                self.add_error("date_sold", "Enter the date the listing sold.")
            elif date_sold > timezone.localdate():
                self.add_error("date_sold", "The sale date cannot be in the future.")
        return cleaned


class ListingPriceForm(forms.Form):
    price = forms.CharField(
        label="New price", help_text="Commas and a dollar sign are fine, for example $425,000.",
        error_messages={"required": REQUIRED["price"]},
    )

    def clean_price(self):
        """Use the same asking-price rules as listing creation."""
        return clean_listing_price(self.cleaned_data["price"])


class PhotoSetForm(forms.Form):
    """US-04: four photos in display order, each with a short description (alt text).

    Existing slots can keep their stored photo or description. Empty slots need an upload.
    """

    SLOTS = (1, 2, 3, 4)

    def __init__(self, *args, require_all=True, existing_descriptions=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.require_all = require_all
        self.existing_descriptions = existing_descriptions or {}
        for n in self.SLOTS:
            self.fields[f"photo_{n}"] = forms.FileField(required=False, label=f"Photo {n}")
            self.fields[f"alt_{n}"] = forms.CharField(
                required=False, max_length=150, label=f"Description of photo {n}"
            )

    def _clean_photo(self, n):
        upload = self.cleaned_data.get(f"photo_{n}")
        if not upload:
            return upload
        if upload.size > photos.MAX_BYTES:
            raise forms.ValidationError(f"Photo {n} is larger than 5 MB. Choose a smaller file.")
        if photos.image_format(upload) not in photos.ALLOWED_FORMATS:
            raise forms.ValidationError(f"Photo {n} must be a JPEG or PNG picture. Choose a different file.")
        return upload

    def clean_photo_1(self):
        return self._clean_photo(1)

    def clean_photo_2(self):
        return self._clean_photo(2)

    def clean_photo_3(self):
        return self._clean_photo(3)

    def clean_photo_4(self):
        return self._clean_photo(4)

    def clean(self):
        cleaned = super().clean()
        sent = [n for n in self.SLOTS if cleaned.get(f"photo_{n}")]
        if not (self.require_all or sent):
            return cleaned
        for n in self.SLOTS:
            if f"photo_{n}" in self.errors:
                continue
            alt_key = f"alt_{n}"
            if n not in sent and n not in self.existing_descriptions:
                self.add_error(f"photo_{n}", f"Choose a JPEG or PNG for photo {n}. All four photos are needed.")
            elif n in sent and alt_key not in self.errors and not cleaned.get(alt_key):
                saved = self.existing_descriptions.get(n, "")
                if saved.strip():
                    cleaned[alt_key] = saved
                else:
                    self.add_error(alt_key, f"Describe photo {n} in a few words, for example 'Front of the house'.")
        return cleaned

    def has_photos(self):
        return all(self.cleaned_data.get(f"photo_{n}") for n in self.SLOTS)

    @property
    def slots(self):
        return [{"n": n, "photo": self[f"photo_{n}"], "alt": self[f"alt_{n}"]} for n in self.SLOTS]
