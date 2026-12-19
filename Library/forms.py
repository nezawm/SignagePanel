from pathlib import Path

from django import forms
from django.conf import settings

from .models import IMAGE_EXTENSIONS, VIDEO_EXTENSIONS


class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class MultipleFileField(forms.FileField):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("widget", MultipleFileInput(attrs={
            "accept": ",".join(sorted(IMAGE_EXTENSIONS | VIDEO_EXTENSIONS)),
        }))
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        files = data if isinstance(data, (list, tuple)) else [data]
        return [super(MultipleFileField, self).clean(f, initial) for f in files]


class UploadForm(forms.Form):
    files = MultipleFileField(label="فایل‌ها (می‌توانید چند فایل انتخاب کنید)")
    duration = forms.IntegerField(label="زمان نمایش هر عکس (ثانیه)", min_value=3, max_value=3600, initial=10)

    def clean_files(self):
        files = self.cleaned_data["files"]
        for f in files:
            if Path(f.name).suffix.lower() not in IMAGE_EXTENSIONS | VIDEO_EXTENSIONS:
                raise forms.ValidationError(f"فرمت فایل «{f.name}» پشتیبانی نمی‌شود.")
            if f.size > settings.MAX_UPLOAD_MB * 1024 * 1024:
                raise forms.ValidationError(f"حجم «{f.name}» بیشتر از {settings.MAX_UPLOAD_MB} مگابایت است.")
        return files
