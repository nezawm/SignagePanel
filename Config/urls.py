from django.conf import settings
from django.urls import include, path
from django.views.static import serve

from Accounts.views import TVLoginView

urlpatterns = [
    # فایل‌های ظاهری؛ چون DEBUG خاموش است خود پروژه آن‌ها را ارسال می‌کند
    path("static/<path:path>", serve, {"document_root": settings.STATIC_ROOT}),
    path("tv/", TVLoginView.as_view(), name="tv_login"),
    path("accounts/", include("Accounts.urls")),
    path("dashboard/", include("Management.urls")),
    path("", include("Screens.urls")),
    path("", include("Library.urls")),
    path("", include("Player.urls")),
]
