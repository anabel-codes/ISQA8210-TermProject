"""Photo fixtures and isolated storage for tests that publish listings."""
from io import BytesIO
from tempfile import TemporaryDirectory
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from PIL import Image


def photo_uploads():
    """Return a fresh set of four readable photographs and their alt texts."""
    buffer = BytesIO()
    Image.new("RGB", (32, 32), "steelblue").save(buffer, "JPEG")
    return {
        **{f"photo_{n}": SimpleUploadedFile(f"photo-{n}.jpg", buffer.getvalue(), "image/jpeg") for n in range(1, 5)},
        **{f"alt_{n}": f"Test property photograph {n}" for n in range(1, 5)},
    }


class IsolatedPhotoStorage:
    @classmethod
    def setUpClass(cls):
        """Keep uploaded test files out of the developer's or deployed media directory."""
        super().setUpClass()
        media = TemporaryDirectory(prefix="ck-publish-tests-")
        cls.addClassCleanup(media.cleanup)
        cls.enterClassContext(override_settings(MEDIA_ROOT=media.name))
