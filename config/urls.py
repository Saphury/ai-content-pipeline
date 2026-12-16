from django.urls import path

from accounts.views import sign_in, sign_out
from . import views

urlpatterns = [
    path("", views.index, name="index"),
    path("login/", sign_in, name="login"),
    path("logout/", sign_out, name="logout"),
    path("check/save/", views.save_record, name="save_record"),
    path("health/", views.health, name="health"),
    # Public development assets are individually allowlisted.
    path("static/app.css", views.static_asset, {"path": "app.css"}, name="css"),
    path("static/app.js", views.static_asset, {"path": "app.js"}, name="js"),
]
