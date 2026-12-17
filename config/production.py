"""Railway-only settings. Fail closed before opening any connection."""
import os
import re

from django.core.exceptions import ImproperlyConfigured
from psycopg.conninfo import conninfo_to_dict


def required(name):
    value = os.environ.get(name, "").strip()
    if not value:
        raise ImproperlyConfigured(f"Missing {name}")
    return value


def production():
    host = required("RAILWAY_PUBLIC_DOMAIN")
    secret = required("DJANGO_SECRET_KEY")
    bucket = required("R2_BUCKET_NAME")
    endpoint = required("R2_ENDPOINT_URL")
    if not (re.fullmatch(r"[a-z0-9-]+\.up\.railway\.app", host)
            and len(secret) >= 50 and len(set(secret)) >= 8
            and required("MEDIA_BACKEND") == "r2"
            and bucket == "pipeline-production-private"
            and re.fullmatch(r"https://[a-f0-9]{32}\.r2\.cloudflarestorage\.com", endpoint)):
        raise ImproperlyConfigured("Invalid production domain, secret or R2 settings")
    try:
        db = conninfo_to_dict(required("DATABASE_URL"))
    except Exception:
        raise ImproperlyConfigured("Invalid private database URL") from None
    if not (re.fullmatch(r"[a-z0-9-]+\.railway\.internal", db.get("host", ""))
            and all(db.get(k) for k in ("user", "password", "dbname"))):
        raise ImproperlyConfigured("A private Railway PostgreSQL connection is required")
    return dict(
        SECRET_KEY=secret, ALLOWED_HOSTS=[host, "healthcheck.railway.app"],
        CSRF_TRUSTED_ORIGINS=["https://" + host],
        SECURE_PROXY_SSL_HEADER=("HTTP_X_FORWARDED_PROTO", "https"),
        SECURE_SSL_REDIRECT=True, SECURE_REDIRECT_EXEMPT=[r"^health/$"],
        SECURE_HSTS_SECONDS=3600, SECURE_REFERRER_POLICY="same-origin",
        SESSION_COOKIE_AGE=8 * 3600, SESSION_IDLE_SECONDS=1800,
        DATABASES={"default": {
            "ENGINE": "django.db.backends.postgresql", "HOST": db["host"],
            "PORT": db.get("port", "5432"), "NAME": db["dbname"], "USER": db["user"],
            "PASSWORD": db["password"], "OPTIONS": {"connect_timeout": 5, "sslmode": "require"},
        }},
        PRIVATE_R2=(endpoint, bucket, required("R2_ACCESS_KEY_ID"), required("R2_SECRET_ACCESS_KEY")),
    )
