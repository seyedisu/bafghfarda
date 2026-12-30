from datetime import date
from pathlib import Path

from django.conf import settings
from django.core.files.storage import FileSystemStorage


class CKEditorStorage(FileSystemStorage):

    @property
    def location(self):
        return Path(settings.MEDIA_ROOT) / "ckeditor"

    @property
    def base_url(self):
        return settings.MEDIA_URL + "ckeditor/"

    def get_available_name(self, name, max_length=None):
        today = date.today()

        filename = name.split("/")[-1]

        name = (
            f"{today.year}/"
            f"{today.month:02d}/"
            f"{today.day:02d}/"
            f"{filename}"
        )

        return super().get_available_name(name, max_length)