from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.validators import UnicodeUsernameValidator
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Max

from Screens.models import Screen

from .access import FLAGS
from .models import PanelProfile


class BaseUserForm(forms.Form):
    """فیلدهای مشترک کاربر پنل و تلویزیون. رمز هنگام ویرایش اختیاری است."""

    username = forms.CharField(label="نام کاربری", max_length=150, validators=[UnicodeUsernameValidator()],
                               widget=forms.TextInput(attrs={"autocomplete": "off", "autocapitalize": "none"}))
    password = forms.CharField(label="رمز عبور", max_length=128, strip=False, required=False,
                               widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}))
    is_active = forms.BooleanField(label="حساب فعال باشد", required=False, initial=True)

    def __init__(self, *args, user=None, **kwargs):
        self.user = user
        if user:
            kwargs["initial"] = {"username": user.username, "is_active": user.is_active,
                                 **kwargs.get("initial", {})}
        super().__init__(*args, **kwargs)
        if user:
            self.fields["password"].label = "رمز جدید (خالی = بدون تغییر)"
        else:
            self.fields["password"].required = True

    def clean_username(self):
        username = self.cleaned_data["username"]
        others = User.objects.filter(username__iexact=username)
        if self.user:
            others = others.exclude(pk=self.user.pk)
        if others.exists():
            raise ValidationError("این نام کاربری قبلاً استفاده شده است.")
        return username

    def fill(self, user):
        user.username = self.cleaned_data["username"]
        user.is_active = self.cleaned_data["is_active"]
        if self.cleaned_data["password"]:
            user.set_password(self.cleaned_data["password"])


class PanelUserForm(BaseUserForm):
    first_name = forms.CharField(label="نام (اختیاری)", max_length=150, required=False)
    is_superuser = forms.BooleanField(label="سوپریوزر (همهٔ دسترسی‌ها + مدیریت کاربران)", required=False)

    field_order = ["username", "first_name", "password", "is_active", "is_superuser", *FLAGS]

    def __init__(self, *args, user=None, actor, **kwargs):
        self.actor = actor
        initial = {}
        if user:
            profile = PanelProfile.objects.filter(user=user).first()
            initial = {"first_name": user.first_name, "is_superuser": user.is_superuser}
            if profile:
                initial.update({flag: getattr(profile, flag) for flag in FLAGS})
        super().__init__(*args, user=user, initial=initial, **kwargs)
        for flag in FLAGS:
            label = PanelProfile._meta.get_field(flag).verbose_name
            self.fields[flag] = forms.BooleanField(label=label, required=False)
        self.order_fields(self.field_order)

    @property
    def permission_fields(self):
        return [self[flag] for flag in FLAGS]

    def clean(self):
        data = super().clean()
        # تا همیشه دست‌کم یک سوپریوزر فعال باقی بماند
        if self.user and self.user.pk == self.actor.pk:
            if not data.get("is_superuser") or not data.get("is_active"):
                raise ValidationError("نمی‌توانید حساب خودتان را غیرفعال یا از سوپریوزری خارج کنید.")
        password = data.get("password")
        if password:
            candidate = User(username=data.get("username", ""), first_name=data.get("first_name", ""))
            try:
                validate_password(password, candidate)
            except ValidationError as error:
                self.add_error("password", error)
        return data

    @transaction.atomic
    def save(self):
        user = self.user or User()
        self.fill(user)
        user.first_name = self.cleaned_data["first_name"]
        user.is_staff = True
        user.is_superuser = self.cleaned_data["is_superuser"]
        user.save()
        PanelProfile.objects.update_or_create(
            user=user, defaults={flag: self.cleaned_data[flag] for flag in FLAGS})
        return user


class TVUserForm(BaseUserForm):
    MIN_PASSWORD = 6  # تایپ روی تلویزیون سخت است

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, user=user, **kwargs)
        if not user:
            self.fields["screen"] = forms.ModelChoiceField(
                label="تلویزیون", queryset=Screen.objects.filter(user__isnull=True), empty_label=None)
            self.order_fields(["screen", "username", "password", "is_active"])

    def clean_password(self):
        password = self.cleaned_data["password"]
        if password and len(password) < self.MIN_PASSWORD:
            raise ValidationError(f"رمز تلویزیون باید حداقل {self.MIN_PASSWORD} کاراکتر باشد.")
        return password

    @transaction.atomic
    def save(self):
        user = self.user or User()
        self.fill(user)
        user.is_staff = user.is_superuser = False
        user.save()
        if not self.user:
            screen = self.cleaned_data["screen"]
            screen.user = user
            screen.save(update_fields=["user"])
        return user


class NewTVForm(TVUserForm):
    """ساخت تلویزیون تازه همراه با حساب ورودش (شماره به‌صورت خودکار)."""

    name = forms.CharField(label="نام تلویزیون", max_length=60, required=False,
                           help_text="خالی = «تلویزیون ۵» و به همین ترتیب")
    field_order = ["name", "username", "password", "is_active"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        del self.fields["screen"]  # تلویزیون همین‌جا ساخته می‌شود
        self.order_fields(self.field_order)

    @transaction.atomic
    def save(self):
        user = User()
        self.fill(user)
        user.is_staff = user.is_superuser = False
        user.save()
        number = (Screen.objects.aggregate(m=Max("number"))["m"] or 0) + 1
        name = self.cleaned_data["name"].strip() or f"تلویزیون {number}"
        Screen.objects.create(number=number, name=name, user=user)
        return user
