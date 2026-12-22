from pathlib import Path
from tempfile import TemporaryDirectory

from django.test import Client, TestCase

from accounts.models import User
from profiles.models import UploadProfile, Profile, SettingsEvent
from .test_media import image


class Preferences(TestCase):
    url = "/models/1/settings/"
    other = "/models/3/settings/"
    data = dict(action="poses")

    def setUp(self):
        self.owner = User.objects.create_user("owner", is_owner=True)
        self.client.force_login(self.owner)

    def test_private(self):
        self.assertRedirects(Client().get(self.url), "/login/")
        csrf = Client(enforce_csrf_checks=True)
        csrf.force_login(self.owner)
        self.assertEqual(csrf.post(self.url, self.data).status_code, 403)
        self.client.force_login(User.objects.create_user("other"))
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_retired_library(self):
        SettingsEvent.objects.create(profile_id=1, actor=self.owner, action="Prompt saved · #1")
        page = self.client.get(self.url)
        self.assertContains(page, "Prompt saved · #1")
        self.assertNotContains(page, "Save prompt")
        self.assertNotContains(page, "Save caption")
        for suffix in ("prompt/", "caption/", "prompt/1/", "caption/1/"):
            path = self.url + suffix
            self.assertEqual(self.client.get(path).status_code, 404)
            self.assertEqual(self.client.post(path, {"action": "text"}).status_code, 404)
        self.assertEqual(self.client.post(self.url, {"action": "text"}).status_code, 403)
        self.assertEqual(SettingsEvent.objects.count(), 1)

    def test_draft(self):
        data = dict(action="mapping", creator="test01", instagram="ig01")
        self.assertEqual(self.client.post(self.url, data).status_code, 302)
        for changes in [dict(instagram="ig03"), dict(creator="p3", instagram="IG01"),
                        dict(instagram="bad id", creator="p3")]:
            self.assertEqual(self.client.post(self.other, dict(data, **changes)).status_code, 400)
        self.assertNotContains(self.client.get(self.other), "ig01")
        self.client.post(self.url, {"action": "unlink"})
        self.assertFalse(UploadProfile.objects.exists())

    def test_references(self):
        with self.settings(PRIVATE_MEDIA_ROOT=Path(self.enterContext(TemporaryDirectory()))):
            self.client.post("/models/1/references/", dict(image=image(), pose="face", previous=0))
            data = dict(action="poses", poses=["face"])
            page = self.client.get(self.url)
            for name in ("Linked accounts", "Instagram", "TikTok", "Facebook"):
                self.assertContains(page, name)
            self.assertNotContains(page, "Preferred reference")
            self.assertEqual(self.client.post(self.url, data).status_code, 403)
            self.assertFalse(SettingsEvent.objects.exists())

    def test_inactive(self):
        Profile.objects.filter(pk=1).update(active=False)
        self.assertContains(self.client.get(self.url), "View only")
        for action in ["text", "mapping", "poses", "unlink"]:
            self.assertEqual(self.client.post(self.url, dict(self.data, action=action)).status_code, 403)
        self.assertFalse(SettingsEvent.objects.exists())

    def test_upload_profile_isolation(self):
        from profiles.models import InstagramDraft
        legacy = InstagramDraft.objects.create(profile_id=1, zernio_profile="legacy", account="legacy-ig")
        self.assertNotContains(self.client.get(self.url), "legacy-ig")
        data = dict(action="mapping", creator="my@brand", tiktok="tt", facebook="123")
        self.assertEqual(self.client.post(self.url, data).status_code, 302)
        self.assertContains(self.client.get(self.url), "my@brand")
        for fields in (dict(tiktok="TT"), dict(facebook="123"), {}, dict(facebook="bad")):
            response = self.client.post(self.other, dict(action="mapping", creator="other", **fields))
            self.assertEqual(response.status_code, 400)
        self.client.post(self.url, {"action": "unlink"})
        legacy.refresh_from_db()
        self.assertEqual(legacy.account, "legacy-ig")
