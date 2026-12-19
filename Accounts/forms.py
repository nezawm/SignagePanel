from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.validators import UnicodeUsernameValidator
from django.db import transaction


class ScreenAccountForm(forms.Form):
    username = forms.CharField(label="نام کاربری تلویزیون", max_length=150,
                               validators=[UnicodeUsernameValidator()])
    password = forms.CharField(label="رمز عبور (حداقل ۶ کاراکتر)", min_length=6, max_length=128,
                               strip=False, widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}))

    def __init__(self, *args, screen, **kwargs):
        self.screen = screen
        initial = {"username": screen.user.username if screen.user else f"tv{screen.number}"}
        super().__init__(*args, initial=initial, auto_id="account_%s", **kwargs)

    def clean_username(self):
        username = self.cleaned_data["username"]
        # نام کاربری مدیر یا تلویزیون دیگر قابل استفاده نیست
        others = User.objects.filter(username__iexact=username)
        if self.screen.user:
            others = others.exclude(pk=self.screen.user.pk)
        if others.exists():
            raise forms.ValidationError("این نام کاربری قبلاً استفاده شده است.")
        return username

    @transaction.atomic
    def save(self):
        user = self.screen.user or User()
        user.username = self.cleaned_data["username"]
        user.set_password(self.cleaned_data["password"])  # تلویزیون باید دوباره وارد شود
        user.is_staff = user.is_superuser = False
        user.save()
        self.screen.user = user
        self.screen.save(update_fields=["user"])
