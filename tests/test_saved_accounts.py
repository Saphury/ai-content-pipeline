from unittest.mock import patch
from django.test import Client, TestCase
from accounts.models import User
from profiles.models import ReferenceProfile
from media_assets.models import SpendEntry


class SavedAccountTests(TestCase):
    one = "/models/1/reference-profiles/"
    three = "/models/3/reference-profiles/"

    def setUp(self):
        self.client.force_login(User.objects.create_user("owner", is_owner=True))

    @patch("media_assets.apify_probe.api")
    def test_local_and_scoped(self, api):
        self.assertContains(self.client.get("/models/1/"), self.one)
        args = dict(platform="instagram", account="https://instagram.com/Demo/?igsh=ignored")
        self.assertRedirects(self.client.post(self.one, args), self.one)
        entry = ReferenceProfile.objects.get()
        self.assertContains(self.client.get(self.one), "https://www.instagram.com/demo/")
        self.assertNotContains(self.client.get(self.three), "@demo")
        self.assertContains(self.client.post(self.one, dict(platform="instagram", account="@DEMO")), "Already saved")
        self.assertRedirects(self.client.post(self.three, args), self.three)
        self.assertEqual(self.client.post(self.three, {"remove": entry.pk}).status_code, 404)
        self.assertRedirects(self.client.post(self.one, {"remove": entry.pk}), self.one)
        self.assertEqual(ReferenceProfile.objects.get().profile_id, 3)
        self.assertFalse(SpendEntry.objects.exists())
        api.assert_not_called()

    def test_access_and_url_validation(self):
        self.assertEqual(Client().get(self.one).status_code, 302)
        for account in ("https://instagram.com/demo/", "https://tiktok.com/@demo/video/123",
                        "https://tiktok.com.example.org/@demo", "bad..name"):
            self.assertContains(self.client.post(self.one, dict(platform="tiktok", account=account)), "selected platform")
        self.assertFalse(ReferenceProfile.objects.exists())
        self.client.post(self.one, dict(platform="tiktok", account="@Demo"))
        self.assertEqual(ReferenceProfile.objects.get().url, "https://www.tiktok.com/@demo")
