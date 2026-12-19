import uuid
from pathlib import Path

from django.db import models, transaction
from django.db.models.signals import post_delete
from django.dispatch import receiver

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
VIDEO_EXTENSIONS = {".mp4", ".m4v", ".mov", ".webm"}


def upload_path(instance, filename):
    return f"uploads/{uuid.uuid4().hex}{Path(filename).suffix.lower()}"


class Media(models.Model):
    IMAGE = "image"
    VIDEO = "video"
    KINDS = [(IMAGE, "عکس"), (VIDEO, "فیلم")]

    screen = models.ForeignKey("Screens.Screen", on_delete=models.CASCADE, related_name="media_items")
    title = models.CharField(max_length=200)
    file = models.FileField(upload_to=upload_path)
    kind = models.CharField(max_length=5, choices=KINDS)
    duration = models.PositiveIntegerField(default=10)  # ثانیه؛ فقط برای عکس
    position = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    processing = models.BooleanField(default=False)  # تا پایان کمپرس ویدیو، روی تلویزیون پخش نمی‌شود
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["position", "id"]

    def __str__(self):
        return self.title


@receiver(post_delete, sender=Media)
def delete_file(sender, instance, **kwargs):
    if instance.file:
        storage, name = instance.file.storage, instance.file.name

        def remove():
            try:
                storage.delete(name)
            except OSError:
                pass  # در ویندوز فایلِ در حال پخش قفل است

        transaction.on_commit(remove)
