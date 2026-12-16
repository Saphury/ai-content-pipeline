"""Development only. A1 runs against the isolated Codex Cloud database."""
import os
from pathlib import Path
import re

from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent
DEBUG = False
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY")
if not SECRET_KEY or not os.environ.get("POSTGRES_PASSWORD"):
    raise ImproperlyConfigured("Initialize development settings and load .env first.")

ALLOWED_HOSTS = ["localhost", "127.0.0.1", "[::1]"]
preview = os.environ.get("PREVIEW_HOST")
if preview:
    if not re.fullmatch(r"[a-z0-9-]+\.chatgpt\.site", preview):
        raise ImproperlyConfigured("Use the exact Codex Cloud preview hostname.")
    ALLOWED_HOSTS.append(preview)

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
# Define the user model before enabling authentication migrations in A2.
INSTALLED_APPS = []
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
    }
]
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "HOST": "127.0.0.1",
        "PORT": "55432",
        "NAME": "pipeline_dev",
        "USER": "pipeline_dev",
        "PASSWORD": os.environ["POSTGRES_PASSWORD"],
        "OPTIONS": {"connect_timeout": 3},
    }
}
USE_TZ = True
TIME_ZONE = "UTC"
