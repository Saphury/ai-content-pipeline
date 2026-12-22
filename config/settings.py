"""Shared Django settings with explicit environment separation."""
import os
from pathlib import Path
import re

from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent
DEBUG = False
ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "accounts",
    "profiles",
    "media_assets",
    "publishing",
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
SESSION_COOKIE_AGE = 7 * 24 * 3600  # Local development only. Production overrides this.
SESSION_EXPIRE_AT_BROWSER_CLOSE = True
CSRF_COOKIE_NAME = "__Host-pipeline-csrf"
CSRF_COOKIE_SECURE = True
CSRF_COOKIE_HTTPONLY = True
CSRF_COOKIE_SAMESITE = "Lax"
CSRF_FAILURE_VIEW = "accounts.views.csrf_failure"
DATA_UPLOAD_MAX_MEMORY_SIZE = 64 * 1024
# Up to 20 selected sources plus signed search and routing fields.
DATA_UPLOAD_MAX_NUMBER_FIELDS = 40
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
        "OPTIONS": {"context_processors": ["django.contrib.auth.context_processors.auth", "config.settings.environment", "config.workspace.navigation"]},
    }
]
USE_TZ = True
TIME_ZONE = "America/New_York"
DATA_UPLOAD_MAX_NUMBER_FILES = 20
PRODUCTION = os.environ.get("PIPELINE_ENV") == "production"
if PRODUCTION:
    from .production import production
    globals().update(production())
    MIDDLEWARE.insert(0, "accounts.middleware.RailwayEdge")
    MIDDLEWARE.insert(MIDDLEWARE.index("accounts.middleware.OwnerRequiredMiddleware"),
                      "accounts.middleware.SessionLimits")
else:
    if (os.environ.get("PIPELINE_ENV", "development") != "development"
            or os.environ.get("MEDIA_BACKEND", "local") != "local"
            or os.environ.get("RAILWAY_ENVIRONMENT_ID")):
        raise ImproperlyConfigured("Invalid development settings. Use private local development only.")
    SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY")
    if not SECRET_KEY or not os.environ.get("POSTGRES_PASSWORD"):
        raise ImproperlyConfigured("Initialize development settings and load .env first.")

    ALLOWED_HOSTS = ["localhost", "127.0.0.1", "[::1]"]
    preview = os.environ.get("PREVIEW_HOST")
    if preview:
        if not re.fullmatch(r"[a-z0-9-]+\.chatgpt\.site", preview):
            raise ImproperlyConfigured("Use the exact Codex Cloud preview hostname.")
        ALLOWED_HOSTS.append(preview)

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
    PRIVATE_MEDIA_ROOT = BASE_DIR / "private" / "objects"


def environment(request):
    from django.conf import settings
    return {"production": settings.PRODUCTION, "operations": not settings.PRODUCTION or settings.SOFT_LAUNCH,
            "sourcing_enabled": not settings.PRODUCTION or settings.APIFY_ENABLED}

# Server-side USD limits. Live submissions remain unavailable.
DAILY_SPEND_USD = os.environ.get("DAILY_SPEND_USD", "0")
MONTHLY_SPEND_USD = os.environ.get("MONTHLY_SPEND_USD", "0")

SOFT_LAUNCH = PRODUCTION and os.environ.get("SOFT_LAUNCH") == "1"
if SOFT_LAUNCH and any(os.environ.get(flag) == "1" for flag in ("KIE_ANALYSIS_ENABLED", "KIE_GENERATION_ENABLED")):
    from .production import required
    KIE_API_KEY = required("KIE_API_KEY")

# Explicit opt-in per service. The provider limits include prior trial bills.
KIE_ANALYSIS_ENABLED = (not PRODUCTION or SOFT_LAUNCH) and os.environ.get("KIE_ANALYSIS_ENABLED") == "1"
KIE_DAILY_USD = os.environ.get("KIE_DAILY_USD", "0")
KIE_MONTHLY_USD = os.environ.get("KIE_MONTHLY_USD", "0")

KIE_GENERATION_ENABLED = (not PRODUCTION or SOFT_LAUNCH) and os.environ.get("KIE_GENERATION_ENABLED") == "1"

# A fixed development campaign start, never computed on application startup.
VALIDATION_START = "" if PRODUCTION else os.environ.get("VALIDATION_START", "")

APIFY_ENABLED = SOFT_LAUNCH and os.environ.get("APIFY_ENABLED") == "1"
if APIFY_ENABLED:
    from .production import required
    APIFY_API_TOKEN = required("APIFY_API_TOKEN")
APIFY_DAILY_USD = os.environ.get("APIFY_DAILY_USD")
APIFY_MONTHLY_USD = os.environ.get("APIFY_MONTHLY_USD")
