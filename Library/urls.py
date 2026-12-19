from django.urls import path, re_path

from . import views

urlpatterns = [
    path("panel/<int:number>/", views.playlist, name="playlist"),
    re_path(r"^media-action/(?P<pk>\d+)/(?P<action>up|down|toggle|delete)/$",
            views.media_action, name="media_action"),
]
