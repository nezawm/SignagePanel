"""بررسی سطح دسترسی. همهٔ ماژول‌ها فقط از همین‌جا می‌پرسند."""
from functools import wraps

from django.core.exceptions import PermissionDenied

from Accounts.permissions import is_manager, manager_required

from .models import PanelProfile

FLAGS = ("can_upload", "can_delete", "can_reorder", "can_toggle",
         "can_manage_tv_accounts", "can_change_password")


def access_of(user):
    """دیکشنری دسترسی‌ها؛ کاربر بدون پروفایل فقط می‌تواند ببیند."""
    if not is_manager(user):
        return dict.fromkeys(FLAGS, False)
    if user.is_superuser:
        return dict.fromkeys(FLAGS, True)
    profile = PanelProfile.objects.filter(user=user).first()
    return {flag: bool(profile and getattr(profile, flag)) for flag in FLAGS}


def require(user, flag):
    if not access_of(user)[flag]:
        raise PermissionDenied


def superuser_required(view):
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_superuser:
            raise PermissionDenied
        return view(request, *args, **kwargs)

    return manager_required(wrapper)
