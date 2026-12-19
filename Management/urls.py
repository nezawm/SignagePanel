from django.urls import path

from . import views

app_name = "manage"

urlpatterns = [
    path("", views.index, name="index"),
    path("users/add/", views.panel_user, name="panel_add"),
    path("users/<int:pk>/", views.panel_user, name="panel_edit"),
    path("tv/new/", views.tv_new, name="tv_new"),
    path("tv/add/", views.tv_user, name="tv_add"),
    path("tv/<int:pk>/", views.tv_user, name="tv_edit"),
    path("users/<int:pk>/delete/", views.delete_user, name="delete"),
]
