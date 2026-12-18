from profiles.views import workspace
from django.urls import path, re_path

from accounts.views import sign_in, sign_out
from media_assets import views as media
from . import views

urlpatterns = [
    path("models/", workspace, name="profiles"),
    re_path(r"^models/(?P<pk>[1-9][0-9]{0,17})/$", workspace, name="profile"),
    path("", views.index, name="index"),
    path("login/", sign_in, name="login"),
    path("logout/", sign_out, name="logout"),
    path("check/save/", views.save_record, name="save_record"),
    path("media/upload/", media.upload, name="upload"),
    path("media/<uuid:pk>/preview/", media.retrieve, name="preview"),
    path("media/<uuid:pk>/download/", media.retrieve, {"download": True}, name="download"),
    path("health/", views.health, name="health"),
    # Public development assets are individually allowlisted.
    path("static/app.css", views.static_asset, {"path": "app.css"}, name="css"),
    path("static/app.js", views.static_asset, {"path": "app.js"}, name="js"),
]
