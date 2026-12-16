from django.urls import path
from django.views.static import serve

from . import views
from .settings import BASE_DIR

urlpatterns = [
    path("", views.index, name="index"),
    path("health/", views.health, name="health"),
    # Only serve the development page's own stylesheet.
    path("static/app.css", serve, {"document_root": BASE_DIR / "static", "path": "app.css"}, name="css"),
]
