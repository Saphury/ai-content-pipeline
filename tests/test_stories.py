from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.test import Client, TestCase
from accounts.models import User
from media_assets.models import Source, SpendEntry


class HighlightTests(TestCase):
    path = "/sources/stories/"
    preview = path + "sample/highlight-travel-0/"

    def setUp(self):
        self.client.force_login(User.objects.create_user("owner", is_owner=True))
        root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(self.settings(PRIVATE_MEDIA_ROOT=root))

    def test_private_development_only(self):
        for url in (self.path, self.preview):
            self.assertEqual(Client().get(url).status_code, 302)
            with self.settings(PRODUCTION=True):
                self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.get(self.preview.replace("travel", "other")).status_code, 404)

    @patch("media_assets.apify_probe.api")
    def test_browse_select_and_import(self, api):
        data = dict(account="https://www.instagram.com/Demo/")
        self.assertContains(self.client.post(self.path, data), "Sample collections for @demo")
        data.update(collection="travel")
        self.assertContains(self.client.post(self.path, data), "On the road")
        self.assertEqual(self.client.get(self.preview)["Content-Type"], "image/png")
        self.assertEqual(self.client.get(self.preview.replace("-0/", "-1/"))["Content-Type"], "video/mp4")
        data.update(action="import", profile=1, route="review")
        for ids in (["highlight-studio-0"], ["highlight-travel-0"] * 2, []):
            self.assertContains(self.client.post(self.path, dict(data, selected=ids)), "distinct previews")
        self.assertFalse(Source.objects.exists())
        data.update(selected=["highlight-travel-0", "highlight-travel-1"])
        self.assertRedirects(self.client.post(self.path, data), "/sources/")
        self.assertEqual(Source.objects.filter(cover=None, profile_id=1, route="review", uses=None).count(), 2)
        self.assertContains(self.client.post(self.path, data), "already saved")
        self.assertEqual(Source.objects.count(), 2)
        self.assertFalse(SpendEntry.objects.exists())
        api.assert_not_called()

    def test_reject_story_link_as_profile(self):
        self.assertContains(self.client.post(self.path, dict(account="https://instagram.com/stories/demo/123/")),
                            "Enter a username")
