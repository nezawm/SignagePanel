"""اجرای سرور اصلی (ویندوز، لینوکس و Docker)."""
import os

os.environ["DJANGO_SETTINGS_MODULE"] = "Config.settings"

from django.conf import settings
from waitress import serve

from Config.env import env_bool, env_int, env_str
from Config.wsgi import application

if __name__ == "__main__":
    # تنظیمات .env هنگام بارگذاری settings خوانده شده است
    host, port = env_str("HOST", "0.0.0.0"), env_int("PORT", 8000)
    options = {}
    if env_bool("BEHIND_PROXY"):
        # فقط وقتی سرور مستقیم در دسترس نیست و همهٔ درخواست‌ها از پروکسی می‌آیند
        options = {"trusted_proxy": "*", "trusted_proxy_headers": {"x-forwarded-proto"}}
    print(f"Server: http://{host}:{port}", flush=True)
    serve(application, host=host, port=port, threads=env_int("THREADS", 16),
          max_request_body_size=2 * 1024 * 1024 * 1024, **options)
