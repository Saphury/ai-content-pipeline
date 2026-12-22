from unittest.mock import patch

from django.conf import settings
from django.db import OperationalError, connection
from django.test import TestCase

from accounts.models import User


class FoundationTests(TestCase):
    def as_owner(self):
        self.client.force_login(User.objects.create_user(username="owner", is_owner=True))

    def test_postgresql_is_reachable(self):
        self.assertEqual(connection.vendor, "postgresql")
        with self.assertNumQueries(1):
            response = self.client.get("/health/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})
        self.assertIn("no-store", response.headers["Cache-Control"])

    def test_health_fails_when_login_table_missing(self):
        # TestCase rolls this schema change back on the isolated test database.
        with connection.cursor() as cursor:
            cursor.execute("ALTER TABLE accounts_loginwindow RENAME TO missing_login_table")
        response = self.client.get("/health/")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json(), {"status": "unavailable"})

    def test_system_check(self):
        self.as_owner()
        response = self.client.get("/settings/")
        self.assertContains(response, "Development")
        self.assertContains(response, "Connected")
        self.assertContains(response, "Check again")
        self.assertIn("no-store", response.headers["Cache-Control"])

    def test_database_error_is_redacted(self):
        self.as_owner()
        error = OperationalError("private-connection-details")
        with patch("config.views.connection") as service:
            service.cursor.side_effect = error
            page = self.client.get("/")
            health = self.client.get("/health/")
        self.assertContains(page, "Unavailable", status_code=503)
        self.assertNotIn(b"private-connection-details", page.content)
        self.assertEqual(health.status_code, 503)
        self.assertEqual(health.json(), {"status": "unavailable"})

    def test_read_only(self):
        self.as_owner()
        for url in ("/", "/health/"):
            self.assertEqual(self.client.head(url).status_code, 200)
            self.assertEqual(self.client.post(url).status_code, 405)

    def test_configuration_is_private(self):
        self.assertNotIn("*", settings.ALLOWED_HOSTS)
        self.assertEqual(self.client.get("/", HTTP_HOST="unknown.invalid").status_code, 400)
        self.as_owner()
        for url in ("/", "/health/", "/.env", "/static/.env", "/config/settings.py"):
            response = self.client.get(url)
            if url not in ("/", "/health/"):
                self.assertEqual(response.status_code, 404)
            for secret in (settings.SECRET_KEY, settings.DATABASES["default"]["PASSWORD"]):
                self.assertNotIn(secret.encode(), response.content)

    def test_stylesheet_available(self):
        response = self.client.get("/static/app.css")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["Content-Type"].split(";")[0], "text/css")
        self.assertIn(b".hero", b"".join(response.streaming_content))

    def test_operational_navigation(self):
        self.as_owner()
        home = self.client.get("/")
        for old in ("Data persistence", "Private media", "System check", "Owner dashboard"):
            self.assertNotContains(home, old)
        for _, links in home.context["sidebar"]:
            for url, name, _, _ in links:
                with self.subTest(name=name):
                    response = self.client.get(url)
                    self.assertContains(response, 'id="sidebar"')
                    self.assertContains(response, 'aria-current="page"')
        self.assertNotContains(self.client.get("/sources/"), "Import privately")
        self.assertContains(self.client.get("/sources/upload/"), "Import privately")
        with self.settings(PRODUCTION=True, SOFT_LAUNCH=True, APIFY_ENABLED=False):
            home = self.client.get("/")
            self.assertNotContains(home, 'href="/drafts/"')
            self.assertNotContains(home, 'href="/sources/discovery/"')
            self.assertContains(home, 'href="/settings/#publishing"')
