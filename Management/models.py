from django.conf import settings
from django.db import models


class PanelProfile(models.Model):
    """سطح دسترسی کاربر پنل. سوپریوزر همیشه همهٔ دسترسی‌ها را دارد."""

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                related_name="panel_profile")
    can_upload = models.BooleanField("افزودن ویدئو و عکس", default=False)
    can_delete = models.BooleanField("حذف فایل", default=False)
    can_reorder = models.BooleanField("تغییر ترتیب پخش", default=False)
    can_toggle = models.BooleanField("توقف و فعال‌سازی پخش فایل", default=False)
    can_manage_tv_accounts = models.BooleanField("ساخت و تغییر یوزر و رمز تلویزیون‌ها", default=False)
    can_change_password = models.BooleanField("تغییر رمز خودش", default=False)

    def __str__(self):
        return str(self.user)
