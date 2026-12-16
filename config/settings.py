"""Development only. Use the isolated Codex Cloud database."""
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
INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "accounts",
    "media_assets",
    "audit",
]
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
AUTH_USER_MODEL = "accounts.User"
LOGIN_URL = "login"
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
     "OPTIONS": {"min_length": 12}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# Chromium treats loopback as trustworthy. Keep secure cookies even in development.
SESSION_COOKIE_NAME = "__Host-pipeline"
SESSION_COOKIE_SECURE = True
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_AGE = 30 * 60
SESSION_EXPIRE_AT_BROWSER_CLOSE = True
CSRF_COOKIE_NAME = "__Host-pipeline-csrf"
CSRF_COOKIE_SECURE = True
CSRF_COOKIE_HTTPONLY = True
CSRF_COOKIE_SAMESITE = "Lax"
CSRF_FAILURE_VIEW = "accounts.views.csrf_failure"
DATA_UPLOAD_MAX_MEMORY_SIZE = 64 * 1024
DATA_UPLOAD_MAX_NUMBER_FIELDS = 20
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "media_assets.limits.UploadLimitMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "accounts.middleware.OwnerRequiredMiddleware",
    # Deny unauthorized private requests before parsing multipart form bodies.
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {"context_processors": ["django.contrib.auth.context_processors.auth"]},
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

# This build must never silently fall back to a simulated or local production store.
if (os.environ.get("PIPELINE_ENV", "development") != "development"
        or os.environ.get("MEDIA_BACKEND", "local") != "local"
        or os.environ.get("RAILWAY_ENVIRONMENT_ID")):
    raise ImproperlyConfigured("A4 supports private local development only.")
PRIVATE_MEDIA_ROOT = BASE_DIR / "private" / "objects"
DATA_UPLOAD_MAX_NUMBER_FILES = 1
