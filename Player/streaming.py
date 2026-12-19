"""ارسال فایل با پشتیبانی از Range (لازم برای پخش ویدیو در مرورگر)."""
import mimetypes
import os
import re

from django.conf import settings
from django.core.exceptions import SuspiciousFileOperation
from django.http import FileResponse, Http404, HttpResponse, StreamingHttpResponse
from django.utils._os import safe_join
from django.utils.http import http_date, parse_http_date_safe

RANGE_RE = re.compile(r"^bytes=(\d*)-(\d*)$")
CHUNK = 256 * 1024
CACHE_CONTROL = "private, max-age=31536000, immutable"


def _not_modified(request, etag, mtime):
    inm = request.headers.get("If-None-Match")
    if inm:
        return etag in [t.strip().removeprefix("W/") for t in inm.split(",")] or inm.strip() == "*"
    since = parse_http_date_safe(request.headers.get("If-Modified-Since", ""))
    return since is not None and mtime <= since


def _read(path, start, length):
    with open(path, "rb") as f:
        f.seek(start)
        while length > 0:
            data = f.read(min(CHUNK, length))
            if not data:
                break
            length -= len(data)
            yield data


def serve_media(request, path):
    try:
        full = safe_join(settings.MEDIA_ROOT, path)
    except SuspiciousFileOperation:
        raise Http404
    if not os.path.isfile(full):
        raise Http404
    size = os.path.getsize(full)
    content_type = mimetypes.guess_type(full)[0] or "application/octet-stream"
    if content_type == "video/quicktime":
        content_type = "video/mp4"  # .mov با H.264 هم‌ساختار mp4 است و در مرورگرهای بیشتری پخش می‌شود
    mtime = int(os.path.getmtime(full))
    etag = f'"{size:x}-{mtime:x}"'
    # نام فایل‌ها یکتا و بدون تغییر است؛ مرورگر اگر نسخهٔ خود را دارد دوباره دانلود نمی‌کند
    if _not_modified(request, etag, mtime):
        response = HttpResponse(status=304)
        response["ETag"] = etag
        response["Cache-Control"] = CACHE_CONTROL
        return response
    match = RANGE_RE.match(request.headers.get("Range", ""))

    if not match or match.groups() == ("", ""):
        response = FileResponse(open(full, "rb"), content_type=content_type)
    else:
        first, last = match.groups()
        if first:
            start = int(first)
            end = min(int(last), size - 1) if last else size - 1
        else:
            start = max(size - int(last), 0)
            end = size - 1
        if start >= size or start > end:
            response = HttpResponse(status=416)
            response["Content-Range"] = f"bytes */{size}"
            return response
        response = StreamingHttpResponse(
            _read(full, start, end - start + 1), status=206, content_type=content_type
        )
        response["Content-Length"] = str(end - start + 1)
        response["Content-Range"] = f"bytes {start}-{end}/{size}"

    response["Accept-Ranges"] = "bytes"
    response["Cache-Control"] = CACHE_CONTROL
    response["ETag"] = etag
    response["Last-Modified"] = http_date(mtime)
    response["X-Content-Type-Options"] = "nosniff"
    return response
