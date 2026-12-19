from django.urls import path

from . import views
from .streaming import serve_media

urlpatterns = [
    path("screen/<int:number>/", views.player, name="player"),
    path("screen/<int:number>/playlist.json", views.playlist_json, name="playlist_json"),
    path("media/<path:path>", serve_media),
]
