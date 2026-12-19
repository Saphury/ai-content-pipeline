import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.core.cache import cache
from django.test import TransactionTestCase, override_settings

from accounts.models import User
from media_assets.models import SpendEntry


@override_settings(DAILY_SPEND_USD="1", MONTHLY_SPEND_USD="2")
class LiveLinks(TransactionTestCase):
    def setUp(self):
        self.client.force_login(User.objects.create_user("owner", is_owner=True))
        token = Path(self.enterContext(TemporaryDirectory())) / "token"
        token.write_text("fixture")
        self.enterContext(patch.dict(os.environ, C5_TOKEN_FILE=str(token), C5_RESULT_FILE=""))
        self.api = self.enterContext(patch("media_assets.apify_probe.api"))
        self.url = "https://www.instagram.com/reel/abc/"
        cache.clear()
        self.addCleanup(cache.clear)

    def post(self, **kwargs):
        return self.client.post("/sources/url/", {"url": self.url, **kwargs})

    def result(self, row):
        quote = self.post().context["quote"]
        self.api.assert_not_called()
        self.post(action="retrieve", quote=quote, url=self.url.replace("abc", "other"))
        self.api.assert_not_called()
        counts = {"result": 1}
        run = dict(id="run", status="SUCCEEDED", usageTotalUsd="0.0027", defaultDatasetId="data",
                   chargedEventCounts=counts, accountedChargedEventCounts=counts)
        self.api.side_effect = [{"data": run}, {"data": dict(run, status="RUNNING")}, {"data": run}, [row]]
        self.assertContains(self.post(action="retrieve", quote=quote), "Waiting for Apify")
        response = self.post(action="retrieve", quote=quote)
        self.assertEqual(sum(len(call.args) == 3 for call in self.api.call_args_list), 1)
        self.assertIsNotNone(SpendEntry.objects.get().actual)
        return response

    def test_reuse(self):
        response = self.result(dict(id="123", shortCode="abc", type="Video",
                                    videoUrl="https://a.cdninstagram.com/private.mp4"))
        self.assertContains(response, "Import privately")
        self.assertNotContains(response, "private.mp4")
        self.assertContains(self.post(url="https://instagram.com/p/abc/?igsh=demo"), "Import privately")
        self.assertEqual(self.api.call_count, 4)

    def test_restricted(self):
        self.assertContains(self.result(dict(error="restricted_page", errorDescription="age-restricted")),
                            "age restriction")

    def test_mismatch(self):
        self.assertContains(self.result(dict(id="123", shortCode="other")), "Import blocked")
