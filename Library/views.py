from django.contrib import messages
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from Accounts.forms import ScreenAccountForm
from Accounts.permissions import manager_required
from Accounts.unlock import is_unlocked
from Management.access import access_of, require
from Screens.models import Screen

from . import compress, services
from .forms import UploadForm
from .models import Media

ACTION_FLAGS = {"up": "can_reorder", "down": "can_reorder", "toggle": "can_toggle", "delete": "can_delete"}


@manager_required
def playlist(request, number):
    screen = get_object_or_404(Screen, number=number)
    if not is_unlocked(request, screen):
        # تا یوزر و رمز تلویزیون وارد نشود، نه چیزی نمایش داده می‌شود نه آپلود پذیرفته می‌شود
        return render(request, "Accounts/unlock.html", {
            "screen": screen,
            "account_form": ScreenAccountForm(screen=screen),
            "reset": bool(screen.user and request.GET.get("reset")
                          and access_of(request.user)["can_manage_tv_accounts"]),
        })
    form = UploadForm()
    if request.method == "POST":
        require(request.user, "can_upload")
        form = UploadForm(request.POST, request.FILES)
        if form.is_valid():
            files = form.cleaned_data["files"]
            services.add_files(screen, files, form.cleaned_data["duration"])
            messages.success(request, f"{len(files)} فایل اضافه شد.")
            return redirect("playlist", number=screen.number)
    compress.recover_stale()
    login_url = request.build_absolute_uri(reverse("tv_login"))
    return render(request, "Library/playlist.html", {
        "screen": screen,
        "form": form,
        "items": screen.media_items.all(),
        "has_processing": screen.media_items.filter(processing=True).exists(),
        "login_url": login_url,
        "account_form": ScreenAccountForm(screen=screen),
    })


@manager_required
@require_POST
def media_action(request, pk, action):
    if action not in ACTION_FLAGS:
        raise Http404
    require(request.user, ACTION_FLAGS[action])
    item = get_object_or_404(Media.objects.select_related("screen"), pk=pk)
    number = item.screen.number
    if not is_unlocked(request, item.screen):
        return redirect("playlist", number=number)
    if action in ("up", "down"):
        services.move(item, action)
    elif action == "toggle":
        item.is_active = not item.is_active
        item.save(update_fields=["is_active"])
    elif action == "delete":
        item.delete()
    return redirect("playlist", number=number)
