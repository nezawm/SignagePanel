"""خواندن فایل .env و متغیرهای محیطی (بدون نیاز به کتابخانهٔ اضافه)."""
import os
from pathlib import Path


def load_env_file(path: Path):
    """مقدارهایی که از قبل در محیط تعریف شده‌اند بازنویسی نمی‌شوند."""
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


def env_str(name, default=""):
    return os.environ.get(name, "").strip() or default


def env_bool(name, default=False):
    value = env_str(name)
    return value.lower() in ("1", "true", "yes", "on") if value else default


def env_int(name, default):
    return int(env_str(name, str(default)))


def env_list(name, default=""):
    return [item.strip() for item in env_str(name, default).split(",") if item.strip()]
