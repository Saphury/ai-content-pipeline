import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.test import Client, TestCase

from accounts.models import User
from media_assets.direct import assets, LinkForm
from media_assets.models import Source, SpendEntry
from .test_media import image


class DirectTests(TestCase):
    path = "/sources/url/"
    url = "https://www.instagram.com/p/abc/"
    row = dict(type="Image", shortCode="abc", displayUrl="https://test.cdninstagram.com/image?signature=private")

    def setUp(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(self.settings(PRIVATE_MEDIA_ROOT=root))
        self.client.force_login(User.objects.create_user("owner", is_owner=True))
        catalog = root / "catalog"
        catalog.write_text(json.dumps({self.url: dict(row=self.row, store="sample", job="test")}))
        self.enterContext(patch.dict(os.environ, C5_RESULT_FILE=str(catalog)))

    def test_import(self):
        with patch("media_assets.direct.download", side_effect=lambda files: [image()]) as fetch:
            response = self.client.post(self.path, dict(url="https://instagram.com/demo/p/abc/?igsh=1"))
            self.assertNotContains(response, "signature")
            data = dict(action="import", profile=1, route="review", url=self.url, ticket="wrong")
            self.assertContains(self.client.post(self.path, data), "Review this link")
            fetch.assert_not_called()
            data["ticket"] = response.context["ticket"]
            self.assertRedirects(self.client.post(self.path, data), "/sources/")
            self.assertContains(self.client.post(self.path, data), "already saved")
            item = Source.objects.get()
            self.assertEqual(item.url, self.url)
            self.assertFalse(item.uses.exists())
            self.assertFalse(SpendEntry.objects.exists())

    def test_boundaries(self):
        self.assertRedirects(Client().get(self.path), "/login/")
        with self.settings(PRODUCTION=True):
            self.assertEqual(self.client.get(self.path).status_code, 404)
        for path in ("stories/person/123", "stories/highlights/123", "person"):
            self.assertFalse(LinkForm(dict(url="https://instagram.com/" + path)).is_valid())
        for fields in (dict(shortCode="other"), dict(displayUrl="https://test.cdninstagram.com.evil.com/"),
                       dict(type="Sidecar", childPosts=[])):
            with self.assertRaises(ValueError):
                assets(self.url, dict(self.row, **fields), "sample")

    def test_tiktok(self):
        url = "https://www.tiktok.com/@demo/video/123"
        link = "https://api.apify.com/v2/key-value-stores/sample/records/123.mp4?signature=private"
        row = dict(webVideoUrl=url, id="123", mediaUrls=[link])
        self.assertEqual(assets(url, row, "sample"), [(link, True)])
        with self.assertRaises(ValueError):
            assets(url, row, "other")
