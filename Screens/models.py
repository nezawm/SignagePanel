from datetime import timedelta

from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.crypto import get_random_string


def new_key():
    # بدون حروف شبیه به هم، تا تایپ آدرس روی تلویزیون راحت باشد
    return get_random_string(8, "abcdefghjkmnpqrstuvwxyz23456789")


class Screen(models.Model):
    number = models.PositiveSmallIntegerField("شماره", unique=True)
    name = models.CharField("نام", max_length=60)
    key = models.CharField(max_length=8, default=new_key, editable=False)  # دیگر استفاده نمی‌شود
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
                                blank=True, editable=False, related_name="screen")  # حساب ورود تلویزیون
    last_seen = models.DateTimeField(null=True, blank=True, editable=False)

    class Meta:
        ordering = ["number"]

    def __str__(self):
        return self.name

    @property
    def is_online(self):
        return bool(self.last_seen and timezone.now() - self.last_seen < timedelta(seconds=90))
