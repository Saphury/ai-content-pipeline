from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.core.exceptions import PermissionDenied
from django.test import Client, TestCase

from accounts.models import User
from media_assets.storage import R2Store, StorageError
from media_assets.uploads import provider_read_url
from profiles.models import Profile, ReferenceVersion, Pose
from .test_media import SimulatedClient, image, picture


class References(TestCase):
    url = "/models/1/references/"

    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(self.settings(PRIVATE_MEDIA_ROOT=self.root))
        self.owner = User.objects.create_user("owner", is_owner=True)
        self.client.force_login(self.owner)

    def send(self, pose="face", previous=0, data=None, url=None):
        return self.client.post(url or self.url, {
            "pose": pose, "previous": previous, "image": image(data),
        })

    def test_reference_upload_limit(self):
        from media_assets.storage import MAX_BYTES, MAX_REFERENCE_BYTES
        with patch("profiles.views.upload_image", side_effect=StorageError):
            self.assertEqual(self.send(data=b"x" * (MAX_BYTES + 1)).status_code, 503)
        self.assertEqual(self.send(data=b"x" * (MAX_REFERENCE_BYTES + 1)).status_code, 400)
        self.assertEqual(self.send(data=b"x" * (MAX_REFERENCE_BYTES + 65536)).status_code, 413)

    def test_all_six_and_separation(self):
        for i, pose in enumerate(Pose.values):
            self.assertEqual(self.send(pose, data=picture(size=(20+i, 20))).status_code, 302)
        self.assertContains(self.client.get(self.url), "6 of 6 saved")
        self.assertContains(self.client.get("/models/3/references/"), "0 of 6 saved")
        self.assertNotContains(self.client.get("/"), "hills.png")
        ref = ReferenceVersion.objects.get(pose="face")
        for kind in ("preview", "download"):
            path = f"{self.url}{ref.original_id.hex}/{kind}/"
            self.assertEqual(self.client.get(path.replace("/1/", "/3/")).status_code, 404)
            self.assertEqual(self.client.get(f"/media/{ref.original_id}/{kind}/").status_code, 404)
            self.assertRedirects(Client().get(path), "/login/")
        with self.assertRaises(PermissionDenied):
            provider_read_url(self.owner, ref.original_id)

    def test_replace_and_recover(self):
        self.send()
        self.assertEqual(self.send(previous=1, data=picture(size=(24, 35))).status_code, 302)
        self.assertContains(self.client.get(self.url), "2 versions")
        for ref in ReferenceVersion.objects.all():
            response = self.client.get(f"{self.url}{ref.original_id.hex}/download/")
            self.assertIn("no-store", response["Cache-Control"])
            expected = picture() if ref.version == 1 else picture(size=(24, 35))
            self.assertEqual(b"".join(response.streaming_content), expected)
            self.assertTrue(ref.original.events.filter(actor=self.owner, action="downloaded").exists())

    def test_conflicts(self):
        self.send()
        self.assertEqual(self.send(previous=1).status_code, 400)
        self.assertEqual(self.send(url="/models/3/references/").status_code, 400)
        self.assertEqual(self.send(data=picture(size=(10, 40))).status_code, 400)
        self.assertEqual(self.client.post("/media/upload/", {"image": image()}).status_code, 400)
        self.assertEqual(ReferenceVersion.objects.count(), 1)

    def test_validation(self):
        self.assertEqual(self.send("invalid").status_code, 400)
        self.assertEqual(self.send(data=b"invalid").status_code, 400)
        self.assertEqual(self.client.post(self.url, {"pose":"face", "image":[image(),image()]}).status_code, 400)
        self.assertEqual(self.send(data=b"x"*10600000).status_code, 413)
        Profile.objects.filter(pk=1).update(active=False)
        self.assertEqual(self.send().status_code, 400)
        self.assertNotContains(self.client.get(self.url), "Save reference")
        self.assertFalse(ReferenceVersion.objects.exists())

    def test_access(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.owner)
        self.assertEqual(client.post(self.url).status_code, 403)
        client.force_login(User.objects.create_user("other"))
        self.assertEqual(client.get(self.url).status_code, 403)
        self.assertEqual(client.post(self.url).status_code, 403)
        self.assertRedirects(Client().get(self.url), "/login/")

    def test_corruption_and_failed_replacement(self):
        self.send()
        with patch("media_assets.storage.LocalStore.put", side_effect=StorageError):
            self.assertEqual(self.send(previous=1, data=picture(size=(9,11))).status_code, 503)
        ref = ReferenceVersion.objects.get()
        self.assertEqual(ref.version, 1)
        (self.root / ref.original.object_key).write_bytes(b"bad")
        self.assertEqual(self.client.get(f"{self.url}{ref.original_id.hex}/preview/").status_code, 503)

    def test_simulated_r2(self):
        with patch("media_assets.uploads.private_store", return_value=R2Store(SimulatedClient(), "test")):
            self.assertEqual(self.send().status_code, 302)
            ref = ReferenceVersion.objects.get()
            self.assertEqual(self.client.get(f"{self.url}{ref.original_id.hex}/preview/").status_code, 200)

    def test_extra_references(self):
        for i, label in enumerate(["Back view", "Side angle"]):
            response = self.client.post(self.url, dict(pose="new", label=label, previous=0,
                                                       image=image(picture(size=(50+i, 29)))))
            self.assertEqual(response.status_code, 302)
        self.assertContains(self.client.get(self.url), "2 additional")
        key = "extra:Back view"
        self.assertEqual(self.send(key, 1).status_code, 302)
        self.assertContains(self.client.get(self.url), "2 versions")
        self.assertNotContains(self.client.get("/models/3/references/"), "Back view")
        self.assertEqual(self.send(key, 0, picture(size=(59, 29)), "/models/3/references/").status_code, 400)
        for label in ["back  VIEW", "Smile", "", "x"*49]:
            result = self.client.post(self.url, dict(pose="new", label=label, previous=0,
                                                      image=image(picture(size=(54, 33)))))
            self.assertEqual(result.status_code, 400)
        self.assertEqual(ReferenceVersion.objects.count(), 3)
