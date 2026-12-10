"""Create four sample listings with four photos each (exterior, interiors, floor plan).

Run once on the testing site after the photos are in seed/demo_photos/:
    python manage.py seed_demo_listings

Photos go through the same validation and resizing as the Add listing form.
Safe to run again: a sample that already exists is skipped.
Do not run this on the live site.
"""

import json
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError

from listings import photos
from listings.forms import PhotoSetForm
from listings.models import Listing, ListingStatus, Neighborhood, PropertyType
from listings.views_admin import save_photo_set

DEFAULT_FOLDER = Path(settings.BASE_DIR) / "seed" / "demo_photos"

# key, street, type, status, neighborhood, zip, price, beds, baths, sqft, lot, year, garage, features, summary
SAMPLES = [
    ("ranch", "7315 Hickory Lane", "Ranch", "Available", "Benson", "68104", 289000, 3, "2", 1450, 8200, 1962, 2,
     ["Single-level living", "Fireplace", "Attached garage", "Fenced backyard"],
     "a single-level brick ranch with a fireplace in the living room and an updated kitchen"),
    ("tudor", "4120 Chandler Place", "Tudor", "Available", "Happy Hollow", "68132", 425000, 4, "2.5", 2640, 9600, 1931, 1,
     ["Original woodwork", "Fireplace", "Hardwood floors", "Mature trees"],
     "a Tudor-style home with hardwood floors, a fireplace and a landscaped front yard"),
    ("townhome", "906 Larimore Court", "Townhome", "Pending", "Rockbrook", "68124", 274900, 2, "1.5", 1300, None, 1998, 1,
     ["Attached garage", "Private patio", "Central air", "Laundry room"],
     "a brick townhome with a bright kitchen, an open living room and a private patio"),
    ("splitentry", "11540 Oakmont Circle", "Split-Entry", "Available", "Rockbrook", "68144", 318500, 4, "2", 1960, 10400, 1978, 2,
     ["Two living levels", "Lower-level family room", "Attached garage", "Fireplace"],
     "a split-entry home with an open main level, a lower-level family room and a two-car garage"),
]


class Command(BaseCommand):
    help = "Create four sample listings with four photos each, using the photos in seed/demo_photos/."

    def add_arguments(self, parser):
        parser.add_argument("--folder", default=str(DEFAULT_FOLDER), help="Folder holding manifest.json and the photos.")

    def handle(self, *args, **options):
        """Add the sample listings and their photos, skipping any sample that already exists."""
        folder = Path(options["folder"])
        try:
            manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
        except OSError:
            raise CommandError(f"No manifest.json in {folder}.")
        plans = {item["key"]: item["photos"] for item in manifest["listings"]}
        missing = [p["file"] for key, *_ in SAMPLES for p in plans[key] if not (folder / p["file"]).is_file()]
        if missing:
            raise CommandError(
                f"{len(missing)} photo file(s) not found in {folder}: {', '.join(missing[:4])}"
                f"{' ...' if len(missing) > 4 else ''}. Run seed/demo_photos/download.py on your computer, then upload the folder."
            )

        call_command("seed_lookups", stdout=self.stdout)
        admin = User.objects.filter(username="carlos").first() or User.objects.filter(is_superuser=True).first()
        if not admin:
            raise CommandError("Create an administrator first so the listings have an owner.")

        made = 0
        for key, street, ptype, status, hood, zip_code, price, beds, baths, sqft, lot, year, garage, features, summary in SAMPLES:
            if Listing.objects.filter(street_address=street).exists():
                self.stdout.write(f"Skipped {street}: already there.")
                continue
            form = self.photo_form(folder, plans[key])
            if not form.is_valid():
                raise CommandError(f"Photos for {street} were rejected: {form.errors.as_text()}")
            with photos.photo_transaction() as new_files:
                listing = Listing.objects.create(
                    street_address=street, zip_code=zip_code, price=Decimal(price),
                    description=(
                        f"<p>{street} is {summary}.</p>"
                        "<p>This is a sample listing for the Sprint 3 demonstration. The photographs are stock images "
                        "and do not show this address.</p>"
                    ),
                    features=features, bedrooms=beds, bathrooms=Decimal(baths), square_feet=sqft,
                    lot_size=lot, year_built=year, garage_spaces=garage,
                    property_type=PropertyType.objects.get(name=ptype),
                    neighborhood=Neighborhood.objects.get(name=hood),
                    current_status=ListingStatus.objects.get(name=status),
                    administrator=admin, last_modified_by=admin,
                )
                save_photo_set(listing, form, new_files)
            made += 1
            self.stdout.write(f"Added {street} with 4 photos.")
        self.stdout.write(self.style.SUCCESS(f"Added {made} sample listings."))

    @staticmethod
    def photo_form(folder, plan):
        """Build the same PhotoSetForm the admin page uses, from the files on disk."""
        data, files = {}, {}
        for n, item in enumerate(plan, 1):
            content = (folder / item["file"]).read_bytes()
            files[f"photo_{n}"] = SimpleUploadedFile(item["file"], content, "image/jpeg")
            data[f"alt_{n}"] = item["alt"]
        return PhotoSetForm(data, files, require_all=True)
