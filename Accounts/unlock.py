"""قفل مدیریت هر تلویزیون: مدیر باید یوزر و رمز همان تلویزیون را وارد کند.

بعد از ورود موفق، تلویزیون تا زمان خروج، تغییر رمز یا ۲۰ دقیقه بی‌کاری باز می‌ماند؛
رفتن به داشبورد و برگشتن، دوباره رمز نمی‌خواهد. هر تلویزیون قفل جداگانه دارد.
"""
import time

SESSION_KEY = "unlocked_screens"
LIFETIME_SECONDS = 20 * 60  # با هر فعالیت تمدید می‌شود


def _alive(data, now):
    return now - data["at"] < LIFETIME_SECONDS


def unlock(request, screen):
    now = time.time()
    store = {k: v for k, v in (request.session.get(SESSION_KEY) or {}).items() if _alive(v, now)}
    store[str(screen.pk)] = {
        "auth": screen.user.get_session_auth_hash(),  # با تغییر رمز باطل می‌شود
        "at": now,
    }
    request.session[SESSION_KEY] = store


def is_unlocked(request, screen):
    data = (request.session.get(SESSION_KEY) or {}).get(str(screen.pk))
    if not (data and screen.user and screen.user.is_active
            and data["auth"] == screen.user.get_session_auth_hash()
            and _alive(data, time.time())):
        return False
    unlock(request, screen)  # تمدید زمان با هر فعالیت
    return True
