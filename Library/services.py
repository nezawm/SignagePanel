from pathlib import Path

from django.db import transaction
from django.db.models import Max

from . import compress
from .models import VIDEO_EXTENSIONS, Media


def add_files(screen, files, duration):
    """فایل‌ها را به انتهای لیست پخش اضافه می‌کند."""
    last = screen.media_items.aggregate(m=Max("position"))["m"] or 0
    for offset, f in enumerate(files, start=1):
        is_video = Path(f.name).suffix.lower() in VIDEO_EXTENSIONS
        media = Media.objects.create(
            screen=screen,
            title=Path(f.name).name[:200],
            file=f,
            kind=Media.VIDEO if is_video else Media.IMAGE,
            duration=duration,
            position=last + offset,
            processing=is_video and compress.enabled(),
        )
        if media.processing:
            compress.start(media.pk)


@transaction.atomic
def move(item, direction):
    """یک مورد را در لیست یک پله بالا یا پایین می‌برد."""
    items = list(item.screen.media_items.all())
    index = next(i for i, m in enumerate(items) if m.pk == item.pk)
    target = index - 1 if direction == "up" else index + 1
    if 0 <= target < len(items):
        items[index], items[target] = items[target], items[index]
        for position, m in enumerate(items, start=1):
            m.position = position
        Media.objects.bulk_update(items, ["position"])
