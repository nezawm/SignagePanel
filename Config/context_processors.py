from django.conf import settings


def asset_version(request):
    """با هر تغییر CSS آدرس آن عوض می‌شود تا مرورگر نسخهٔ قدیمی را نشان ندهد."""
    files = (settings.STATIC_ROOT / "css").glob("*.css")
    return {"asset_version": max((f.stat().st_mtime_ns for f in files), default=0)}
