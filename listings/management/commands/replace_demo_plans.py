"""Replace the known demonstration plans, preserving other uploaded photographs."""
import json
from io import BytesIO

from django.core.management.base import BaseCommand, CommandError

from listings.management.commands.seed_demo_listings import DEFAULT_FOLDER
from listings.models import ListingPhoto
from listings.photos import image_format, photo_transaction, resized_jpeg


PLAN_ALTS = {
    "Floor plan drawing of a single-level ranch home": "ranch",
    "Floor plan drawing of a two-story house": "tudor",
    "First floor plan drawing of a compact home": "townhome",
    "Floor plan drawing of a small bungalow": "splitentry",
    "Illustrative published floor plan": "ranch",
    # Include the exterior replacements from the local review before interiors were requested.
    "Front of a single-level ranch house with a landscaped lawn": "ranch",
    "Tudor-style building with timber framing and brick walls": "tudor",
    "Row of stone townhouses overlooking a lawn in Bath, England": "townhome",
    "Two-story suburban house with a two-car garage and green lawn": "splitentry",
}


class Command(BaseCommand):
    help = "Preview replacement of known demo plans; back up database/media before using --apply."

    def add_arguments(self, parser):
        """Require explicit application; previews never write database or media files."""
        parser.add_argument("--apply", action="store_true")
        parser.add_argument("--folder", default=str(DEFAULT_FOLDER))

    def handle(self, *args, **options):
        """Validate the full replacement batch, then save new files and rows atomically."""
        from pathlib import Path

        folder = Path(options["folder"])
        try:
            manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
            replacements = {item["key"]: item["photos"][3] for item in manifest["listings"]}
            candidates = list(ListingPhoto.objects.filter(
                display_order=4, alternative_text__in=PLAN_ALTS,
            ).order_by("pk"))
            prepared = []
            for photo in candidates:
                item = replacements[PLAN_ALTS[photo.alternative_text]]
                if item["kind"] != "interior":
                    raise ValueError("The replacement must be an interior photograph.")
                upload = BytesIO((folder / item["file"]).read_bytes())
                if image_format(upload) not in {"JPEG", "PNG"}:
                    raise ValueError(f"Unreadable photograph: {item['file']}")
                prepared.append((photo, item, resized_jpeg(upload)))
        except (OSError, ValueError, KeyError, IndexError) as error:
            raise CommandError(f"No photos changed: {error}") from error

        for photo, item, _ in prepared:
            self.stdout.write(f"Listing {photo.listing_id}, photo 4: {item['file']}")
        if not options["apply"]:
            self.stdout.write(f"Preview: {len(prepared)} replacement(s). Back up database/media, then use --apply.")
            return

        # Original files remain available for recovery; never overwrite a stored image.
        with photo_transaction() as written:
            for photo, item, content in prepared:
                photo.image_file.save(f"listing-{photo.listing_id}-interior-4.jpg", content, save=False)
                written.append((photo.image_file.storage, photo.image_file.name))
                photo.alternative_text = item["alt"]
                photo.save(update_fields=["image_file", "alternative_text"])
        self.stdout.write(self.style.SUCCESS(f"Replaced {len(prepared)} demo image(s)."))
