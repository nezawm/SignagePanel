from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

urlpatterns = [
    path("login/", views.LoginView.as_view(), name="login"),
    path("password/", views.change_password, name="password"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("screen/<int:number>/", views.save_screen_account, name="screen_account"),
    path("screen/<int:number>/unlock/", views.unlock_screen, name="screen_unlock"),
]
