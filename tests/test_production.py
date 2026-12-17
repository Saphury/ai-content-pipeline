import os
import secrets
import time
from pathlib import Path
from unittest.mock import patch

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase, TestCase, override_settings

from accounts.models import User
from config.production import production


class RailwayBuildTests(SimpleTestCase):
    def test_production_build_requires_no_mounts(self):
        # Railway rejected the local certificate mount before starting the build.
        dockerfile = (Path(settings.BASE_DIR) / "Dockerfile").read_text()
        self.assertNotIn("--mount", dockerfile.lower())


def config():
    return {
        "RAILWAY_PUBLIC_DOMAIN": "example.up.railway.app",
        "DATABASE_URL": "postgresql://owner@postgres.railway.internal/app?password=synthetic",
        "DJANGO_SECRET_KEY": secrets.token_urlsafe(64),
        "MEDIA_BACKEND": "r2", "R2_BUCKET_NAME": "pipeline-production-private",
        "R2_ACCESS_KEY_ID": "fake", "R2_SECRET_ACCESS_KEY": "fake",
        "R2_ENDPOINT_URL": "https://" + "a" * 32 + ".r2.cloudflarestorage.com",
    }


class DeploymentTests(TestCase):
    def test_separation(self):
        for name in config():
            env = config()
            del env[name]
            with patch.dict(os.environ, env, clear=True), self.assertRaises(ImproperlyConfigured):
                production()
        for name, value in [("DATABASE_URL", "postgresql://localhost/test"),
                            ("R2_BUCKET_NAME", "pipeline-a4-private-test"),
                            ("MEDIA_BACKEND", "local"), ("RAILWAY_PUBLIC_DOMAIN", "*")]:
            with patch.dict(os.environ, {**config(), name: value}), self.assertRaises(ImproperlyConfigured):
                production()

    def setUp(self):
        with patch.dict(os.environ, config()):
            options = production()
        db = options.pop("DATABASES")
        self.assertEqual(db["default"]["OPTIONS"]["sslmode"], "require")
        stack = list(settings.MIDDLEWARE)
        stack.insert(0, "accounts.middleware.RailwayEdge")
        stack.insert(stack.index("accounts.middleware.OwnerRequiredMiddleware"),
                     "accounts.middleware.SessionLimits")
        self.enterContext(override_settings(PRODUCTION=True, MIDDLEWARE=stack, **options))
        self.client.defaults.update(HTTP_HOST="example.up.railway.app",
                                    HTTP_X_REAL_IP="192.0.2.10", HTTP_X_FORWARDED_PROTO="https")
        self.password = secrets.token_urlsafe()
        User.objects.create_user("owner", password=self.password, is_owner=True)

    def test_https(self):
        self.assertEqual(self.client.get("/", HTTP_X_FORWARDED_PROTO="http").status_code, 301)
        self.assertIn("max-age=3600", self.client.get("/login/")["Strict-Transport-Security"])
        self.assertEqual(self.client.get("/", HTTP_HOST="healthcheck.railway.app").status_code, 400)
        self.assertEqual(self.client.get("/health/", HTTP_HOST="healthcheck.railway.app",
                                         HTTP_X_FORWARDED_PROTO="http").status_code, 200)

    def test_edge_limit(self):
        for i in range(6):
            page = self.client.post("/login/", {"username": "owner", "password": "wrong"},
                                    HTTP_X_FORWARDED_FOR=f"192.0.2.{i}")
        self.assertEqual(page.status_code, 429)
        self.assertEqual(self.client.post("/login/", HTTP_X_REAL_IP="invalid").status_code, 400)
        self.assertEqual(self.client.post("/login/", HTTP_X_REAL_IP="192.0.2.11").status_code, 200)

    def test_session_limits(self):
        for field, age in [("started", 28800), ("active", 1800)]:
            self.client.post("/login/", {"username": "owner", "password": self.password})
            self.assertEqual(self.client.get("/").status_code, 200)
            session = self.client.session
            session[field] = int(time.time()) - age
            session.save()
            self.assertEqual(self.client.get("/").status_code, 302)
            self.assertNotIn("_auth_user_id", self.client.session)
