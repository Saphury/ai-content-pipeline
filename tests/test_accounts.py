from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from io import StringIO
import secrets
from unittest.mock import patch

from django.conf import settings
from django.contrib.sessions.models import Session
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import IntegrityError, connections, transaction
from django.test import Client, TestCase, TransactionTestCase
from django.utils import timezone

from accounts.models import LoginWindow, User


class OwnerSetupTests(TestCase):
    @patch("accounts.management.commands.create_owner.sys.stdin.isatty", return_value=True)
    def test_owner_setup_checks_password_and_cannot_replace_owner(self, _):
        password = secrets.token_urlsafe(25)
        output = StringIO()
        with patch("accounts.management.commands.create_owner.getpass",
                   side_effect=["short", password, "different", password, password]):
            call_command("create_owner", stdout=output, stderr=output)
        text = output.getvalue()
        self.assertNotIn(password, text)
        self.assertIn("too short", text)
        self.assertIn("do not match", text)
        owner = User.objects.get(username="owner")
        self.assertTrue(owner.is_owner and owner.is_active)
        self.assertFalse(owner.is_staff or owner.is_superuser)
        self.assertNotEqual(owner.password, password)
        self.assertTrue(owner.check_password(password))
        with self.assertRaises(CommandError):
            call_command("create_owner")
        with self.assertRaises(IntegrityError), transaction.atomic():
            User.objects.create_user("other", is_owner=True)

    @patch("accounts.management.commands.create_owner.sys.stdin.isatty", return_value=False)
    def test_owner_setup_refuses_piped_passwords(self, _):
        with self.assertRaises(CommandError):
            call_command("create_owner")
        self.assertFalse(User.objects.exists())


class OwnerAccessTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.password = secrets.token_urlsafe(30)
        cls.owner = User.objects.create_user("owner", password=cls.password, is_owner=True)
        cls.member = User.objects.create_user("other", password=cls.password, is_staff=True)

    def sign_in(self, name="owner", password=None, **headers):
        return self.client.post("/login/", {
            "username": name, "password": password or self.password,
        }, **headers)

    def test_private_by_default_and_no_registration(self):
        self.assertRedirects(self.client.get("/"), "/login/")
        page = self.client.get("/login/")
        self.assertContains(page, "Sign in")
        self.assertNotContains(page, "Connected")
        self.assertIn("no-store", page.headers["Cache-Control"])
        for path in ("/admin/", "/signup/", "/register/", "/setup/", "/password_reset/"):
            self.assertEqual(self.client.get(path).status_code, 404)
        self.assertEqual(self.client.get("/health/").json(), {"status": "ok"})

    def test_valid_owner_and_fixed_redirect(self):
        response = self.client.post("/login/?next=https://example.org/", {
            "username": "owner", "password": self.password, "next": "https://example.org/",
        })
        self.assertRedirects(response, "/")
        self.assertContains(self.client.get("/"), "Owner dashboard")
        self.assertRedirects(self.client.get("/login/"), "/")
        self.assertFalse(LoginWindow.objects.exists())

    def test_inactive_non_owner_and_incorrect_credentials_are_indistinguishable(self):
        self.owner.is_active = False
        self.owner.save()
        for name, password in [("unknown", self.password), ("owner", self.password),
                               ("other", self.password), ("other", "incorrect")]:
            page = self.sign_in(name, password)
            self.assertContains(page, "Sign-in failed")
            self.assertNotContains(page, password)
            self.assertNotIn("_auth_user_id", self.client.session)
        self.assertRedirects(self.client.get("/"), "/login/")

    def test_non_owner_session_and_revoked_owner_denied(self):
        self.client.force_login(self.member)
        self.assertEqual(self.client.get("/").status_code, 403)
        self.client.force_login(self.owner)
        User.objects.filter(pk=self.owner.pk).update(is_owner=False)
        self.assertEqual(self.client.get("/").status_code, 403)

    def test_inactive_session_denied(self):
        self.sign_in()
        User.objects.filter(pk=self.owner.pk).update(is_active=False)
        self.assertRedirects(self.client.get("/"), "/login/")

    def test_throttle_persists_across_clients_and_expires(self):
        for i in range(5):
            self.assertContains(self.sign_in(password="bad", HTTP_X_FORWARDED_FOR=f"10.0.0.{i}"),
                                "Sign-in failed")
        self.client = Client()
        response = self.sign_in()
        self.assertEqual(response.status_code, 429)
        self.assertTrue(0 < int(response["Retry-After"]) <= 300)
        self.assertNotIn("_auth_user_id", self.client.session)
        self.assertEqual(LoginWindow.objects.get().failures, 5)
        self.assertNotIn("127.0.0.1", LoginWindow.objects.get().source)
        LoginWindow.objects.update(expires_at=timezone.now() - timedelta(seconds=1))
        self.assertRedirects(self.sign_in(), "/")

    def test_success_clears_failures_only_for_that_source(self):
        self.sign_in(password="bad")
        self.sign_in(password="bad", REMOTE_ADDR="192.0.2.1")
        self.assertEqual(LoginWindow.objects.count(), 2)
        self.sign_in()
        self.assertEqual(LoginWindow.objects.count(), 1)

    def test_session_rotation_cookie_settings_and_logout_invalidation(self):
        session = self.client.session
        session["preexisting"] = True
        session.save()
        response = self.sign_in()
        cookie = response.cookies[settings.SESSION_COOKIE_NAME]
        self.assertNotEqual(cookie.value, session.session_key)
        self.assertTrue(cookie["httponly"] and cookie["secure"])
        self.assertEqual(cookie["samesite"], "Lax")
        self.assertFalse(cookie["max-age"])
        key = cookie.value
        self.assertEqual(self.client.get("/logout/").status_code, 405)
        self.assertRedirects(self.client.post("/logout/"), "/login/")
        self.assertFalse(Session.objects.filter(session_key=key).exists())
        self.client.cookies[settings.SESSION_COOKIE_NAME] = key
        self.assertRedirects(self.client.get("/"), "/login/")

    def test_expired_session_cannot_load_dashboard(self):
        self.sign_in()
        record = Session.objects.get(session_key=self.client.session.session_key)
        remaining = (record.expire_date - timezone.now()).total_seconds()
        self.assertEqual(settings.SESSION_COOKIE_AGE, 604800)
        self.assertTrue(604790 < remaining <= 604800)
        record.expire_date = timezone.now() - timedelta(seconds=1)
        record.save()
        self.assertRedirects(self.client.get("/"), "/login/")

    def test_password_reset_invalidates_open_sessions(self):
        self.sign_in()
        self.owner.set_password(secrets.token_urlsafe())
        self.owner.save()
        self.assertRedirects(self.client.get("/"), "/login/")
        self.assertContains(self.sign_in(), "Sign-in failed")

    def test_login_and_logout_require_csrf(self):
        self.client = Client(enforce_csrf_checks=True)
        page = self.client.get("/login/", secure=True)
        csrf = page.cookies[settings.CSRF_COOKIE_NAME]
        self.assertTrue(csrf["secure"] and csrf["httponly"])
        self.assertEqual(self.sign_in().status_code, 403)
        self.assertEqual(self.sign_in(HTTP_X_CSRFTOKEN=csrf.value,
                                     HTTP_ORIGIN="https://example.org").status_code, 403)
        response = self.sign_in(HTTP_X_CSRFTOKEN=csrf.value)
        self.assertRedirects(response, "/")
        rotated = response.cookies[settings.CSRF_COOKIE_NAME].value
        self.assertNotEqual(csrf.value, rotated)
        self.assertEqual(self.client.post("/logout/").status_code, 403)
        self.assertContains(self.client.get("/"), "Owner dashboard")
        self.assertRedirects(self.client.post("/logout/", HTTP_X_CSRFTOKEN=rotated), "/login/")


class ConcurrentLoginTests(TransactionTestCase):
    def test_concurrent_attempts_share_the_same_limit(self):
        def submit(_):
            try:
                return Client().post("/login/", {
                    "username": "unknown", "password": secrets.token_urlsafe(),
                }).status_code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=7) as pool:
            results = list(pool.map(submit, range(7)))
        self.assertEqual(sorted(results), [200] * 5 + [429] * 2)
        self.assertEqual(LoginWindow.objects.get().failures, 5)
