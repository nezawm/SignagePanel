from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from Accounts.permissions import screen_of
from Screens.models import Screen

from .access import FLAGS, superuser_required
from .forms import NewTVForm, PanelUserForm, TVUserForm
from .models import PanelProfile


@superuser_required
def index(request):
    panel_users = []
    for user in User.objects.filter(screen__isnull=True).select_related("panel_profile").order_by("username"):
        profile = getattr(user, "panel_profile", None)
        granted = [PanelProfile._meta.get_field(f).verbose_name
                   for f in FLAGS if profile and getattr(profile, f)]
        panel_users.append({"user": user, "granted": granted})
    screens = Screen.objects.select_related("user")
    return render(request, "Management/index.html", {
        "panel_users": panel_users,
        "tv_screens": [s for s in screens if s.user],
        "free_screens": [s for s in screens if not s.user],
    })


def _user_page(request, form, title, template="Management/user_form.html"):
    return render(request, template, {"form": form, "title": title})


@superuser_required
def panel_user(request, pk=None):
    user = get_object_or_404(User, pk=pk, screen__isnull=True) if pk else None
    form = PanelUserForm(request.POST or None, user=user, actor=request.user)
    if request.method == "POST" and form.is_valid():
        saved = form.save()
        if saved.pk == request.user.pk:
            update_session_auth_hash(request, saved)  # با تغییر رمز خودتان خارج نشوید
        messages.success(request, f"کاربر «{saved.username}» ذخیره شد.")
        return redirect("manage:index")
    return _user_page(request, form, f"ویرایش کاربر {user.username}" if pk else "کاربر جدید پنل")


@superuser_required
def tv_user(request, pk=None):
    user = get_object_or_404(User, pk=pk, screen__isnull=False) if pk else None
    if not user and not Screen.objects.filter(user__isnull=True).exists():
        messages.error(request, "همهٔ تلویزیون‌ها حساب دارند.")
        return redirect("manage:index")
    initial = {}
    if not user and request.GET.get("screen", "").isdigit():
        initial["screen"] = Screen.objects.filter(number=request.GET["screen"]).first()
    form = TVUserForm(request.POST or None, user=user, initial=initial)
    if request.method == "POST" and form.is_valid():
        saved = form.save()
        messages.success(request, f"حساب تلویزیون «{saved.username}» ذخیره شد.")
        return redirect("manage:index")
    title = f"ویرایش حساب {screen_of(user).name}" if user else "حساب جدید تلویزیون"
    return _user_page(request, form, title)


@superuser_required
def tv_new(request):
    form = NewTVForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        saved = form.save()
        messages.success(request, f"{saved.screen.name} با حساب «{saved.username}» ساخته شد.")
        return redirect("manage:index")
    return _user_page(request, form, "تلویزیون جدید")


@superuser_required
@require_POST
def delete_user(request, pk):
    user = get_object_or_404(User, pk=pk)
    if user.pk == request.user.pk:
        messages.error(request, "حساب خودتان را نمی‌توانید حذف کنید.")
    else:
        name = user.username
        user.delete()  # تلویزیون و فایل‌هایش باقی می‌مانند
        messages.success(request, f"کاربر «{name}» حذف شد.")
    return redirect("manage:index")
