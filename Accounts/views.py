from django.contrib import messages
from django.contrib.auth import authenticate, update_session_auth_hash
from django.contrib.auth import views as auth_views
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from Management.access import require
from Screens.models import Screen

from .forms import ScreenAccountForm
from .permissions import manager_required, screen_of
from .unlock import is_unlocked, unlock

TV_SESSION_SECONDS = 365 * 24 * 60 * 60


class LoginView(auth_views.LoginView):
    template_name = "Accounts/login.html"

    def form_valid(self, form):
        response = super().form_valid(form)
        if screen_of(self.request.user):
            self.request.session.set_expiry(TV_SESSION_SECONDS)  # تلویزیون وارد بماند
        return response

    def get_success_url(self):
        screen = screen_of(self.request.user)
        if screen:
            return reverse("player", args=[screen.number])
        return super().get_success_url()


class TVAuthenticationForm(AuthenticationForm):
    error_messages = {**AuthenticationForm.error_messages,
                      "invalid_login": "نام کاربری یا رمز عبور اشتباه است."}

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if not screen_of(user):
            # حساب مدیر نباید روی تلویزیون باز بماند
            raise ValidationError("این صفحه فقط برای حساب تلویزیون است.", code="not_tv")


class TVLoginView(LoginView):
    template_name = "Accounts/tv_login.html"
    authentication_form = TVAuthenticationForm

    def get(self, request, *args, **kwargs):
        # تلویزیونی که قبلاً وارد شده، بعد از روشن شدن مستقیم پخش می‌کند
        screen = screen_of(request.user)
        if screen:
            return redirect("player", number=screen.number)
        return super().get(request, *args, **kwargs)


@manager_required
@require_POST
def unlock_screen(request, number):
    screen = get_object_or_404(Screen, number=number)
    # فقط بررسی می‌شود؛ مدیر همچنان با حساب خودش وارد می‌ماند
    user = authenticate(request, username=request.POST.get("username", ""),
                        password=request.POST.get("password", ""))
    if user and screen.user and user.pk == screen.user.pk:
        unlock(request, screen)
    else:
        messages.error(request, "نام کاربری یا رمز این تلویزیون اشتباه است.")
    return redirect("playlist", number=screen.number)


@manager_required
@require_POST
def save_screen_account(request, number):
    require(request.user, "can_manage_tv_accounts")
    screen = get_object_or_404(Screen, number=number)
    # تغییر حساب موجود: یا تلویزیون باز باشد یا رمز مدیر وارد شود
    if screen.user and not is_unlocked(request, screen):
        if not request.user.check_password(request.POST.get("manager_password", "")):
            messages.error(request, "رمز مدیر اشتباه است.")
            return redirect("playlist", number=screen.number)
    form = ScreenAccountForm(request.POST, screen=screen)
    if form.is_valid():
        form.save()
        unlock(request, screen)
        messages.success(request, "حساب ورود تلویزیون ذخیره شد.")
    else:
        for errors in form.errors.values():
            for error in errors:
                messages.error(request, error)
    return redirect("playlist", number=screen.number)


@manager_required
def change_password(request):
    require(request.user, "can_change_password")
    form = PasswordChangeForm(request.user, request.POST or None)
    if request.method == "POST" and form.is_valid():
        update_session_auth_hash(request, form.save())
        messages.success(request, "رمز شما تغییر کرد.")
        return redirect("dashboard")
    return render(request, "Accounts/password.html", {"form": form})
