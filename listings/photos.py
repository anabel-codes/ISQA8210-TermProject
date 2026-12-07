"""US-04 photo helpers: validate JPEG or PNG uploads and resize them for the free-tier disk."""

from io import BytesIO

from django.core.files.base import ContentFile
from PIL import Image, ImageOps

MAX_BYTES = 5 * 1024 * 1024
LONG_SIDE = 1600
QUALITY = 82
ALLOWED_FORMATS = {"JPEG", "PNG"}


def image_format(upload):
    """Return the real image format of an upload, or None when it is not a readable picture."""
    try:
        upload.seek(0)
        with Image.open(upload) as img:
            fmt = img.format
            img.verify()
        return fmt
    except Exception:
        return None
    finally:
        upload.seek(0)


def resized_jpeg(upload):
    """Return the upload as a JPEG ContentFile, at most 1600 px on the long side, quality 82."""
    upload.seek(0)
    with Image.open(upload) as img:
        img = ImageOps.exif_transpose(img)
        img.thumbnail((LONG_SIDE, LONG_SIDE), Image.LANCZOS)
        if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
            rgba = img.convert("RGBA")
            flat = Image.new("RGB", rgba.size, "white")
            flat.paste(rgba, mask=rgba.split()[3])
            img = flat
        else:
            img = img.convert("RGB")
        buffer = BytesIO()
        img.save(buffer, "JPEG", quality=QUALITY, optimize=True)
    return ContentFile(buffer.getvalue())
