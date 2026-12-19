"""کمپرس خودکار ویدیوها پس از آپلود (با ffmpeg).

ویدیوی آپلودشده تا پایان کمپرس روی تلویزیون پخش نمی‌شود (processing=True)؛ سپس با نسخهٔ سبک‌تر
(H.264، حداکثر Full HD، بدون صدا چون پخش‌کننده بی‌صداست، آمادهٔ پخش سریع) جایگزین می‌شود.
اگر ffmpeg نصب نباشد یا خطا بدهد، همان فایل اصلی بدون تغییر می‌ماند.
"""
import logging
import os
import shutil
import subprocess
import threading
import uuid
from datetime import timedelta
from pathlib import Path

from django.conf import settings
from django.db import close_old_connections
from django.utils import timezone

from .models import Media

log = logging.getLogger(__name__)

_lock = threading.Lock()  # هر بار فقط یک ویدیو کمپرس می‌شود تا سرور سنگین نشود
_running = set()
_running_guard = threading.Lock()

# ضلع بلندتر حداکثر ۱۹۲۰ پیکسل؛ ضلع دیگر متناسب (زوج)
SCALE = "scale='if(gt(iw,ih),min(1920,iw),-2)':'if(gt(iw,ih),-2,min(1920,ih))'"


def _ffmpeg():
    return shutil.which(getattr(settings, "FFMPEG_PATH", "ffmpeg") or "ffmpeg")


def enabled():
    return bool(getattr(settings, "COMPRESS_VIDEOS", False) and _ffmpeg())


def start(pk):
    with _running_guard:
        _running.add(pk)
    threading.Thread(target=_run, args=(pk,), daemon=True).start()


def recover_stale():
    """اگر سرور وسط کمپرس خاموش شده باشد، فایل اصلی دوباره قابل پخش می‌شود."""
    with _running_guard:
        busy = list(_running)
    Media.objects.filter(processing=True, created_at__lt=timezone.now() - timedelta(minutes=2)) \
        .exclude(pk__in=busy).update(processing=False)


def transcode(src, dst):
    cmd = [
        _ffmpeg(), "-y", "-loglevel", "error", "-i", str(src),
        "-map", "0:v:0", "-an", "-vf", SCALE,
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "26",
        "-maxrate", "5M", "-bufsize", "10M", "-pix_fmt", "yuv420p",
        "-threads", "2", "-movflags", "+faststart", str(dst),
    ]
    subprocess.run(cmd, check=True, timeout=3 * 3600, stdin=subprocess.DEVNULL,
                   stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def _run(pk):
    out = None
    try:
        with _lock:
            media = Media.objects.filter(pk=pk).first()
            if media is None:
                return
            src = Path(media.file.path)
            rel = f"uploads/{uuid.uuid4().hex}.mp4"
            out = Path(settings.MEDIA_ROOT) / rel
            out.parent.mkdir(parents=True, exist_ok=True)
            old_name = media.file.name
            try:
                transcode(src, out)
                smaller = out.stat().st_size < src.stat().st_size
                keep_new = smaller or src.suffix.lower() == ".mov"  # mov (مثلاً HEVC آیفون) روی همه‌جا پخش نمی‌شود
            except Exception as exc:  # noqa: BLE001 — هر خطا یعنی فایل اصلی بماند
                log.warning("کمپرس ویدیو %s ناموفق بود: %s", pk, getattr(exc, "stderr", exc))
                keep_new = False
            if keep_new:
                updated = Media.objects.filter(pk=pk, file=old_name).update(file=rel, processing=False)
                if updated:
                    media.file.storage.delete(old_name)
                    out = None  # فایل جدید استفاده شد
                    return
            Media.objects.filter(pk=pk).update(processing=False)
    except Exception:  # noqa: BLE001
        log.exception("خطا در کمپرس ویدیو %s", pk)
        Media.objects.filter(pk=pk).update(processing=False)
    finally:
        if out is not None and out.exists():
            try:
                os.remove(out)
            except OSError:
                pass
        with _running_guard:
            _running.discard(pk)
        close_old_connections()
