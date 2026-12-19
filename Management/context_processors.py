from django.utils.functional import SimpleLazyObject

from Accounts.permissions import is_manager

from .access import access_of


def access(request):
    user = getattr(request, "user", None)
    if user is None:
        return {}
    return {
        "access": SimpleLazyObject(lambda: access_of(user)),
        "is_superadmin": is_manager(user) and user.is_superuser,
    }
