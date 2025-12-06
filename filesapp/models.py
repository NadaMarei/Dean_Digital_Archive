# filesapp/models.py
from django.db import models
from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.utils import timezone
import os

file_storage = FileSystemStorage(location=settings.FILE_STORAGE_ROOT)

class ManagedFile(models.Model):
    file = models.FileField(storage=file_storage, upload_to="")
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    uploaded_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return self.name

    def filename(self):
        return os.path.basename(self.file.name)
