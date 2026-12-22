from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
import hashlib
from io import BytesIO, StringIO
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from botocore.exceptions import ClientError
from django.core.exceptions import ImproperlyConfigured, PermissionDenied
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.db import OperationalError, connections
from django.test import Client, TestCase, TransactionTestCase
from django.utils import timezone
from PIL import Image

from accounts.models import User
from media_assets.models import FileRecord
from media_assets.storage import MAX_BYTES, LocalStore, R2Store, StorageError
from media_assets.uploads import provider_read_url, upload_image


def picture(fmt="PNG", size=(32, 24), **options):
    output = BytesIO()
    Image.new("RGB", size, "green").save(output, format=fmt, **options)
    return output.getvalue()


def image(data=None, name="hills.png", mime="image/png"):
    return SimpleUploadedFile(name, picture() if data is None else data, content_type=mime)


class SimulatedClient:
    """In-memory S3 protocol double. Never issues an HTTP request."""

    def __init__(self):
        self.objects = {}

    def put_object(self, *, Bucket, Key, Body, ContentType, CacheControl, IfNoneMatch):
        assert CacheControl == "private, no-store" and IfNoneMatch == "*"
        assert ContentType in {"image/png", "image/jpeg"}
        if (Bucket, Key) in self.objects:
            raise ClientError({"Error": {"Code": "PreconditionFailed"}}, "PutObject")
        self.objects[Bucket, Key] = Body

    def get_object(self, *, Bucket, Key):
        if (Bucket, Key) not in self.objects:
            raise ClientError({"Error": {"Code": "NoSuchKey"}}, "GetObject")
        return {"Body": BytesIO(self.objects[Bucket, Key])}

    def delete_object(self, *, Bucket, Key):
        self.objects.pop((Bucket, Key), None)


class MediaChecks:
    def setUp(self):
        self.owner = User.objects.create_user("owner", is_owner=True)
        self.other = User.objects.create_user("other")
        self.client.force_login(self.owner)
        self.store = self.make_store()
        self.enterContext(patch("media_assets.uploads.private_store", return_value=self.store))

    def post(self, file):
        return self.client.post("/media/upload/", {"image": file, "object_key": "arbitrary"})

    def save(self):
        self.assertEqual(self.post(image()).status_code, 302)
        return FileRecord.objects.get()

    def test_roundtrip_preserves_original_and_audits(self):
        for fmt, ext, mime in [("PNG", "png", "image/png"), ("JPEG", "jpg", "image/jpeg")]:
            data = picture(fmt)
            result = self.post(image(data, f"../my <hills>.{ext}", mime))
            self.assertEqual(result.status_code, 302)
            record = FileRecord.objects.get(content_type=mime)
            self.assertEqual(record.owner, self.owner)
            self.assertEqual(record.state, "ready")
            self.assertEqual(record.filename, f"my _hills_.{ext}")
            self.assertEqual((record.width, record.height), (32, 24))
            self.assertRegex(record.object_key, r"^media/[a-f0-9]{32}$")
            self.assertEqual(record.sha256, hashlib.sha256(data).hexdigest())
            self.assertNotContains(self.client.get("/settings/"), record.object_key)
            preview = self.client.get(f"/media/{record.pk}/preview/")
            self.assertEqual(preview["Content-Type"], "image/png")
            self.assertIn("no-store", preview["Cache-Control"])
            response = self.client.get(f"/media/{record.pk}/download/")
            self.assertIn("attachment", response["Content-Disposition"])
            self.assertEqual(response["X-Content-Type-Options"], "nosniff")
            self.assertIn("no-store", response["Cache-Control"])
            self.assertEqual(b"".join(response.streaming_content), data)
            self.assertCountEqual(record.events.filter(actor=self.owner).values_list(
                "action", flat=True), ["uploaded", "downloaded"])

    def test_repeat_same_bytes_reuses_record_and_history(self):
        record = self.save()
        self.assertEqual(self.post(image(name="duplicate.png")).status_code, 302)
        self.assertEqual(FileRecord.objects.get().pk, record.pk)
        self.assertEqual(record.events.count(), 1)
        self.assertEqual(self.post(image(picture(size=(64, 32)))).status_code, 302)
        self.assertEqual(FileRecord.objects.count(), 2)

    def test_failed_write_is_private_and_can_be_retried(self):
        with patch.object(self.store, "put", side_effect=StorageError("sensitive-raw-error")):
            self.assertNotContains(self.post(image()), "sensitive-raw-error", status_code=503)
        failed = FileRecord.objects.get()
        self.assertEqual(failed.state, "failed")
        self.assertEqual(self.post(image()).status_code, 302)
        self.assertNotEqual(FileRecord.objects.get(state="ready").pk, failed.pk)

    def test_private_by_default_and_old_owner_denied(self):
        record = self.save()
        links = [f"/media/{record.pk}/{action}/" for action in ("preview", "download")]
        self.assertEqual(self.client.get("/" + record.object_key).status_code, 404)
        self.client.logout()
        for path in links:
            self.assertRedirects(self.client.get(path), "/login/")
        self.assertEqual(self.post(image()).status_code, 302)
        self.client.force_login(self.other)
        self.assertEqual(self.post(image()).status_code, 403)
        for path in links:
            self.assertEqual(self.client.get(path).status_code, 403)
        User.objects.filter(pk=self.owner.pk).update(is_owner=False)
        User.objects.filter(pk=self.other.pk).update(is_owner=True)
        for path in links:
            self.assertEqual(self.client.get(path).status_code, 404)
        self.assertNotContains(self.client.get("/settings/"), record.filename)
        self.assertEqual(FileRecord.objects.count(), 1)

    def test_form_requires_csrf_and_one_file(self):
        client = Client(enforce_csrf_checks=True)
        self.assertRedirects(client.post("/media/upload/", {"image": image()}), "/login/")
        client.force_login(self.owner)
        self.assertEqual(client.post("/media/upload/", {"image": image()}).status_code, 403)
        self.assertEqual(self.client.get("/media/upload/").status_code, 405)
        self.assertEqual(self.post([image(), image()]).status_code, 400)
        self.assertFalse(FileRecord.objects.exists())

    def test_reject_invalid_content_and_limits_before_storage(self):
        animated = picture(save_all=True, append_images=[Image.new("RGB", (32, 24), "red")])
        for file in [image(b""), image(b"text"), image(picture()[:38]), image(animated),
                     image(name="x.jpg"), image(mime="image/jpeg"), image(name="x.svg"),
                     image(picture("GIF")), image(picture(size=(6001, 1))),
                     image(picture(size=(4001, 3000))), image(b"x" * (MAX_BYTES + 1))]:
            self.assertEqual(self.post(file).status_code, 400)
        self.assertEqual(self.post(image(b"x" * (MAX_BYTES + 65536))).status_code, 413)
        self.assertFalse(FileRecord.objects.exists())

    def test_damaged_or_missing_objects_never_served(self):
        record = self.save()
        key = record.object_key
        self.store.remove(key)
        self.store.put(key, b"X" * record.size_bytes, record.content_type)
        for action in ["preview", "download"]:
            self.assertEqual(self.client.get(f"/media/{record.id}/{action}/").status_code, 503)
        self.store.remove(key)
        self.assertEqual(self.client.get(f"/media/{record.id}/download/").status_code, 503)
        self.assertEqual(record.events.count(), 1)

    def test_failed_verification_compensates_and_hides_record(self):
        with patch.object(self.store, "read", return_value=b"incomplete"):
            self.assertEqual(self.post(image()).status_code, 503)
        record = FileRecord.objects.get()
        self.assertEqual(record.state, "failed")
        self.assertEqual(record.events.get().action, "failed")
        self.assertNotContains(self.client.get("/settings/"), record.filename)
        self.assertEqual(self.client.get(f"/media/{record.id}/download/").status_code, 404)
        with self.assertRaises(StorageError):
            self.store.read(record.object_key)

    def test_pending_cleanup_after_interruption(self):
        with patch.object(self.store, "read", side_effect=StorageError("private-details")), \
                patch.object(self.store, "remove", side_effect=StorageError("private-details")):
            page = self.post(image())
        self.assertNotContains(page, "private-details", status_code=503)
        pending = FileRecord.objects.get()
        self.assertEqual(pending.state, "pending")
        self.assertEqual(self.client.get(f"/media/{pending.pk}/preview/").status_code, 404)
        call_command("cleanup_uploads", stdout=StringIO())
        self.assertTrue(self.store.read(pending.object_key))
        ready = upload_image(self.owner, image(picture(size=(24, 24))))
        FileRecord.objects.update(created_at=timezone.now() - timedelta(hours=2))
        call_command("cleanup_uploads", stdout=StringIO())
        with self.assertRaises(StorageError):
            self.store.read(pending.object_key)
        self.assertTrue(self.store.read(ready.object_key))
        self.assertEqual(pending.events.get().action, "failed")

    def test_audit_failure_keeps_upload_unavailable(self):
        with patch("media_assets.uploads.log", side_effect=OperationalError("private")):
            self.assertEqual(self.post(image()).status_code, 503)
        self.assertFalse(FileRecord.objects.filter(state="ready").exists())
        with self.assertRaises(StorageError):
            self.store.read(FileRecord.objects.get().object_key)

    def test_immutable_storage_key_and_traversal_protection(self):
        record = self.save()
        original = self.store.read(record.object_key)
        with self.assertRaises(StorageError):
            self.store.put(record.object_key, b"other", record.content_type)
        self.assertEqual(self.store.read(record.object_key), original)
        for key in ("../secret", "/absolute", "checks/abc", "media/../../private"):
            with self.assertRaises(StorageError):
                self.store.read(key)


class LocalMediaTests(MediaChecks, TestCase):
    def make_store(self):
        return LocalStore(Path(self.enterContext(TemporaryDirectory())))

    def test_private_modes_and_no_local_signing(self):
        record = self.save()
        path = self.store.root / record.object_key
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        self.assertEqual(path.parent.stat().st_mode & 0o777, 0o700)
        with self.assertRaises(PermissionDenied):
            provider_read_url(self.owner, record.pk)

    def test_production_and_unknown_backends_fail_closed(self):
        for override in [{"PIPELINE_ENV": "production"}, {"MEDIA_BACKEND": "simulated"},
                         {"RAILWAY_ENVIRONMENT_ID": "test"}]:
            result = subprocess.run([sys.executable, "-c", "import config.settings"],
                                    env={**os.environ, **override}, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(b"Missing RAILWAY_PUBLIC_DOMAIN" if "PIPELINE_ENV" in override else b"private local development only", result.stderr)


class SimulatedR2Tests(MediaChecks, TestCase):
    def make_store(self):
        return R2Store(SimulatedClient(), "test-bucket")

    def test_offline_signed_get_scope(self):
        record = self.save()
        endpoint = "https://" + "a" * 32 + ".r2.cloudflarestorage.com"
        signer = R2Store.configured(endpoint, "test-bucket", "offline-example", "synthetic")
        with patch.object(self.store.client, "generate_presigned_url",
                          create=True, wraps=signer.client.generate_presigned_url) as sign:
            with self.assertRaises(PermissionDenied):
                provider_read_url(self.other, record.pk)
            sign.assert_not_called()
            url = provider_read_url(self.owner, record.pk)
            sign.assert_called_once_with("get_object", Params={
                "Bucket": "test-bucket", "Key": record.object_key}, ExpiresIn=300, HttpMethod="GET")
        parsed = urlsplit(url)
        self.assertEqual(endpoint, "https://" + parsed.netloc)
        self.assertEqual(parsed.path, "/test-bucket/" + record.object_key)
        self.assertEqual(parse_qs(parsed.query)["X-Amz-Expires"], ["300"])
        self.assertNotContains(self.client.get("/settings/"), "X-Amz-")
        self.assertTrue(record.events.filter(action="link_issued").exists())

    def test_no_implicit_credentials_or_arbitrary_endpoint(self):
        with self.assertRaises(ImproperlyConfigured):
            R2Store.configured("https://invalid.example", "bucket", "fake", "fake")
        with self.assertRaises(ImproperlyConfigured):
            R2Store.configured("https://" + "a"*32 + ".r2.cloudflarestorage.com", "bucket", "", "")


class ConcurrentMediaTests(TransactionTestCase):
    def test_parallel_same_file_creates_one_original_and_event(self):
        owner = User.objects.create_user("owner", is_owner=True)
        data = picture()

        def submit(_):
            try:
                return upload_image(owner, image(data)).pk
            except StorageError:
                # An identical upload can still be pending on the other connection.
                return None
            finally:
                connections.close_all()

        with TemporaryDirectory() as root, self.settings(PRIVATE_MEDIA_ROOT=Path(root)):
            with ThreadPoolExecutor(max_workers=4) as pool:
                results = list(pool.map(submit, range(4)))
            original = FileRecord.objects.get()
            self.assertIn(original.pk, results)
            self.assertEqual(original.state, "ready")
            self.assertEqual(original.events.get().action, "uploaded")
            self.assertEqual(list((Path(root) / "media").iterdir()), [Path(root) / original.object_key])
