from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.clickjacking import xframe_options_sameorigin

from Accounts.permissions import is_manager, screen_of
from Screens.models import Screen


def _can_view(user, screen):
    """فقط حساب همان تلویزیون یا مدیر (برای پیش‌نمایش)."""
    own = screen_of(user)
    return is_manager(user) or bool(own and own.pk == screen.pk)


@never_cache
@xframe_options_sameorigin  # برای پیش‌نمایش داخل پنل
def player(request, number):
    if not request.user.is_authenticated:
        return redirect_to_login(request.get_full_path(), login_url="tv_login")
    screen = get_object_or_404(Screen, number=number)
    if not _can_view(request.user, screen):
        own = screen_of(request.user)
        if own:
            return redirect("player", number=own.number)
        raise PermissionDenied
    return render(request, "Player/player.html", {"screen": screen})


@never_cache
def playlist_json(request, number):
    if not request.user.is_authenticated:
        return JsonResponse({"error": "login"}, status=401)
    screen = get_object_or_404(Screen, number=number)
    if not _can_view(request.user, screen):
        return JsonResponse({"error": "forbidden"}, status=403)
    if screen_of(request.user):
        # پیش‌نمایش مدیر، تلویزیون را «آنلاین» نشان نمی‌دهد
        Screen.objects.filter(pk=screen.pk).update(last_seen=timezone.now())
        today = timezone.localdate().isoformat()
        if request.session.get("renewed") != today:
            request.session["renewed"] = today  # روزی یک بار نشست تمدید می‌شود
    items = [
        {"id": m.id, "kind": m.kind, "url": m.file.url, "duration": m.duration}
        for m in screen.media_items.filter(is_active=True, processing=False)
    ]
    return JsonResponse({"items": items})
