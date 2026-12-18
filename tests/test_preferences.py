from pathlib import Path
from tempfile import TemporaryDirectory

from django.test import Client, TestCase

from accounts.models import User
from profiles.models import InstagramDraft, Profile, SettingsEvent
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
        data = dict(action="mapping", zernio_profile="test01", account="ig01")
        self.assertEqual(self.client.post(self.url, data).status_code, 302)
        for changes in [dict(account="ig03"), dict(zernio_profile="p3", account="IG01"),
                        dict(account="bad id", zernio_profile="p3")]:
            self.assertEqual(self.client.post(self.other, dict(data, **changes)).status_code, 400)
        self.assertNotContains(self.client.get(self.other), "ig01")
        self.client.post(self.url, {"action": "unlink"})
        self.assertFalse(InstagramDraft.objects.exists())

    def test_references(self):
        with self.settings(PRIVATE_MEDIA_ROOT=Path(self.enterContext(TemporaryDirectory()))):
            self.client.post("/models/1/references/", dict(image=image(), pose="face", previous=0))
            data = dict(action="poses", poses=["face"])
            self.assertEqual(self.client.post(self.other, data).status_code, 400)
            self.assertEqual(self.client.post(self.url, data).status_code, 302)
            self.assertEqual(Profile.objects.get(pk=1).preferred_poses, ["face"])
            self.client.post(self.url, dict(action="poses"))
            self.assertEqual(Profile.objects.get(pk=1).preferred_poses, [])

    def test_inactive(self):
        Profile.objects.filter(pk=1).update(active=False)
        self.assertContains(self.client.get(self.url), "View only")
        for action in ["text", "mapping", "poses", "unlink"]:
            self.assertEqual(self.client.post(self.url, dict(self.data, action=action)).status_code, 403)
        self.assertFalse(SettingsEvent.objects.exists())
