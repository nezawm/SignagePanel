"""تفکیک دسترسی مدیر پنل و حساب تلویزیون‌ها."""
from functools import wraps

from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied


def screen_of(user):
    """تلویزیونِ متصل به این حساب؛ برای بقیهٔ کاربران None."""
    return getattr(user, "screen", None) if user.is_authenticated else None


def is_manager(user):
    return user.is_authenticated and user.is_staff and screen_of(user) is None


def manager_required(view):
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if is_manager(request.user):
            return view(request, *args, **kwargs)
        # حساب تلویزیون هم به ورود مدیر می‌رود تا بتوان با حساب مدیر جایگزینش کرد
        if not request.user.is_authenticated or screen_of(request.user):
            return redirect_to_login(request.get_full_path(), login_url="login")
        raise PermissionDenied

    return wrapper
