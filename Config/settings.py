"""تنظیمات پروژه. مقدارهای وابسته به سرور از متغیرهای محیطی یا .env خوانده می‌شوند (نمونه: .env.example)."""
import secrets
import sys
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from .env import env_bool, env_int, env_list, env_str, load_env_file

BASE_DIR = Path(__file__).resolve().parent.parent
load_env_file(BASE_DIR / ".env")
# محل دیتابیس، کلید و فایل‌های آپلودی (در Docker یک volume است)
DATA_DIR = Path(env_str("DATA_DIR") or BASE_DIR)

TESTING = len(sys.argv) > 1 and sys.argv[1] == "test"
DEBUG = env_bool("DEBUG")

SECRET_KEY = env_str("SECRET_KEY")
if not SECRET_KEY:
    if TESTING:
        SECRET_KEY = "django-insecure-test-only-key"
    else:
        # بار اول ساخته و در secret.key نگه داشته می‌شود
        key_file = DATA_DIR / "secret.key"
        if not key_file.is_file():
            key_file.write_text(secrets.token_urlsafe(50), encoding="utf-8")
        SECRET_KEY = key_file.read_text(encoding="utf-8").strip()
        if not SECRET_KEY:
            raise ImproperlyConfigured("فایل secret.key خالی است؛ آن را پاک کنید تا دوباره ساخته شود.")

# برنامه پشت reverse proxy (با HTTPS) اجرا می‌شود و دامنه را خود پروکسی کنترل می‌کند.
ALLOWED_HOSTS = env_list("ALLOWED_HOSTS") + ["127.0.0.1"]
CSRF_TRUSTED_ORIGINS = env_list("CSRF_TRUSTED_ORIGINS")
INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "Accounts",
    "Screens",
    "Library",
    "Player",
    "Management",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "Config.urls"
WSGI_APPLICATION = "Config.wsgi.application"

TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [BASE_DIR / "templates"],
    "APP_DIRS": True,
    "OPTIONS": {"context_processors": [
        "django.template.context_processors.request",
        "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages",
        "Management.context_processors.access",
        "Config.context_processors.asset_version",
    ]},
}]

DB_HOST = env_str("DB_HOST")
# اگر DB_HOST تنظیم شود PostgreSQL، وگرنه SQLite
if DB_HOST:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": env_str("DB_NAME", "postgres"),
            "USER": env_str("DB_USER", "postgres"),
            "PASSWORD": env_str("DB_PASSWORD"),
            "HOST": DB_HOST,
            "PORT": env_str("DB_PORT", "5432"),
            "CONN_MAX_AGE": 60,
            "CONN_HEALTH_CHECKS": True,
        }
    }
else:
    # SQLite؛ مسیر پیش‌فرض داخل DATA_DIR است
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": Path(env_str("SQLITE_PATH") or DATA_DIR / "db.sqlite3"),
            "OPTIONS": {
                # چند worker همزمان: WAL و قفل از اول تراکنش تا خطای «database is locked» نگیریم
                "timeout": 20,
                "transaction_mode": "IMMEDIATE",
                "init_command": "PRAGMA journal_mode=WAL; PRAGMA synchronous=NORMAL;",
            },
        }
    }

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
]

LANGUAGE_CODE = "fa"
TIME_ZONE = "Asia/Tehran"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "static"  # فونت و CSS

MEDIA_URL = "/media/"
MEDIA_ROOT = DATA_DIR / "media"
MAX_UPLOAD_MB = env_int("MAX_UPLOAD_MB", 500)  # حداکثر حجم هر فایل
# کمپرس خودکار ویدیو هنگام آپلود (نیاز به ffmpeg؛ اگر نصب نباشد فایل همان‌طور که هست پخش می‌شود)
COMPRESS_VIDEOS = env_bool("COMPRESS_VIDEOS", True) and not TESTING
FFMPEG_PATH = env_str("FFMPEG_PATH", "ffmpeg")

LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "dashboard"
LOGOUT_REDIRECT_URL = "login"

# امنیت روی سرور (پشت reverse proxy با HTTPS)
if env_bool("HTTPS") and not TESTING:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True

# خطاها (از جمله دلیل خطای CSRF) در ترمینال یا لاگ سرور نوشته می‌شوند
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "loggers": {"django": {"handlers": ["console"], "level": env_str("LOG_LEVEL", "WARNING")}},
}