from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from django.core.exceptions import PermissionDenied
from django.db import IntegrityError, OperationalError, connections, transaction
from django.db.models.deletion import ProtectedError
from django.test import Client, TestCase, TransactionTestCase

from accounts.models import User
from audit.models import AuditEvent
from media_assets.models import FileRecord
from media_assets.services import owner_check, save_check


class PersistenceTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user("owner", is_owner=True)
        cls.other = User.objects.create_user("other")

    def test_save_requires_owner_and_post(self):
        self.assertRedirects(self.client.post("/check/save/"), "/login/")
        self.client.force_login(self.other)
        self.assertEqual(self.client.post("/check/save/").status_code, 403)
        with self.assertRaises(PermissionDenied):
            save_check(self.other)
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get("/check/save/").status_code, 405)
        self.assertFalse(FileRecord.objects.exists())

    def test_save_requires_csrf(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.owner)
        self.assertEqual(client.post("/check/save/").status_code, 403)
        self.assertFalse(FileRecord.objects.exists())

    def test_server_controls_record_and_activity(self):
        self.client.force_login(self.owner)
        self.assertContains(self.client.get("/settings/"), "Save test record")
        response = self.client.post("/check/save/", {
            "owner": self.other.pk, "object_key": "../bad", "filename": "untrusted",
        })
        self.assertRedirects(response, "/settings/")
        record = FileRecord.objects.get()
        event = AuditEvent.objects.get()
        self.assertEqual(record.owner, self.owner)
        self.assertEqual(record.state, FileRecord.State.CHECK)
        self.assertRegex(record.object_key, "^checks/[0-9a-f]{32}$")
        self.assertEqual(record.filename, "persistence-check.txt")
        self.assertEqual(event.actor, self.owner)
        self.assertEqual(event.file_record_id, record.id)
        self.assertIsNone(owner_check(self.other))
        page = self.client.get("/settings/")
        self.assertContains(page, str(record.pk))
        self.assertContains(page, "Test record saved by owner")
        self.assertNotContains(page, record.object_key)
        self.assertNotContains(page, "Save test record")
        self.assertIn("no-store", page.headers["Cache-Control"])
        self.client.post("/logout/")
        self.assertNotContains(self.client.get("/login/"), str(record.pk))

    def test_refresh_and_retries_keep_the_original_history(self):
        self.client.force_login(self.owner)
        self.client.post("/check/save/")
        original = FileRecord.objects.values().get()
        history = AuditEvent.objects.values().get()
        self.client.post("/check/save/")
        self.client.get("/settings/")
        self.assertEqual(FileRecord.objects.values().get(), original)
        self.assertEqual(AuditEvent.objects.values().get(), history)

    def test_new_owner_cannot_read_previous_owners_check(self):
        old = save_check(self.owner)
        User.objects.filter(pk=self.owner.pk).update(is_owner=False)
        User.objects.filter(pk=self.other.pk).update(is_owner=True)
        self.other.refresh_from_db()
        self.client.force_login(self.other)
        page = self.client.get("/settings/")
        self.assertContains(page, "Save test record")
        self.assertNotContains(page, str(old.pk))
        self.assertNotEqual(save_check(self.other).pk, old.pk)

    def test_history_write_failure_rolls_back_and_retry_works(self):
        self.client.force_login(self.owner)
        with patch.object(AuditEvent.objects, "create", side_effect=OperationalError("private")):
            page = self.client.post("/check/save/")
        self.assertContains(page, "Save unconfirmed", status_code=503)
        self.assertNotIn(b"private", page.content)
        self.assertFalse(FileRecord.objects.exists())
        self.assertFalse(AuditEvent.objects.exists())
        self.assertRedirects(self.client.post("/check/save/"), "/settings/")
        self.assertEqual(AuditEvent.objects.count(), 1)

    def test_constraints_and_history_protection(self):
        record = save_check(self.owner)
        for field, value in (("sha256", "wrong"), ("object_key", "/absolute"),
                             ("object_key", "https://example.org/asset"), ("size_bytes", -1)):
            with self.assertRaises(IntegrityError), transaction.atomic():
                FileRecord.objects.update(**{field: value})
        with self.assertRaises(IntegrityError), transaction.atomic():
            AuditEvent.objects.create(actor=self.owner, file_record=record,
                                      action=AuditEvent.Action.CHECK_SAVED)
        with self.assertRaises(ProtectedError):
            record.delete()
        with self.assertRaises(ProtectedError):
            self.owner.delete()


class ConcurrentSaveTests(TransactionTestCase):
    def test_simultaneous_saves_create_one_record_and_one_event(self):
        owner = User.objects.create_user("owner", is_owner=True)

        def save(_):
            try:
                return save_check(owner).pk
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=5) as pool:
            ids = list(pool.map(save, range(5)))
        self.assertEqual(len(set(ids)), 1)
        self.assertEqual(FileRecord.objects.count(), 1)
        self.assertEqual(AuditEvent.objects.get().file_record_id, ids[0])
