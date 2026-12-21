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

    def result(self, row, cost="0.0027"):
        quote = self.post().context["quote"]
        self.api.assert_not_called()
        self.post(action="retrieve", quote=quote, url=self.url.replace("abc", "other").replace("/123", "/456"))
        self.api.assert_not_called()
        counts = {"result": 1}
        if row.get("mediaUrls"):
            counts["video-download"] = 1
        run = dict(id="run", status="SUCCEEDED", usageTotalUsd=cost, defaultKeyValueStoreId="testStore", defaultDatasetId="data",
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

    def test_tiktok_video(self):
        self.url = "https://www.tiktok.com/@demo/video/123"
        self.assertContains(self.post(), "USD 0.0060")
        link = "https://api.apify.com/v2/key-value-stores/testStore/records/video.mp4?signature=hidden"
        response = self.result(dict(id="123", webVideoUrl=self.url, mediaUrls=[link]), "0.006")
        self.assertContains(response, "Import privately")
        self.assertNotContains(response, "signature=")
        body = self.api.call_args_list[0].args[2]
        self.assertEqual(body["postURLs"], [self.url])
        self.assertTrue(body["shouldDownloadVideos"])
        self.assertFalse(body["scrapeRelatedVideos"])
        entry = SpendEntry.objects.get()
        self.assertEqual(str(entry.reserved), "0.500000")
        self.assertEqual(entry.estimate, entry.actual)
        self.assertContains(self.post(), "Import privately")
        self.assertEqual(self.api.call_count, 4)

    def test_tiktok_slideshow(self):
        self.url = "https://www.tiktok.com/@demo/photo/123"
        self.assertContains(self.post(), "USD 0.0047")
        images = [dict(tiktokLink=f"https://p16.tiktokcdn-eu.com/{i}.jpeg") for i in (2, 1)]
        row = dict(id="123", webVideoUrl=self.url.replace("/photo/", "/video/"),
                   isSlideshow=True, slideshowImageLinks=images)
        response = self.result(row, "0.0047")
        self.assertContains(response, "2 files")
        self.assertFalse(self.api.call_args_list[0].args[2]["shouldDownloadVideos"])
        from media_assets.direct import assets
        self.assertEqual(assets(self.url, row, ""), [(s["tiktokLink"], False) for s in images])
        images[1]["tiktokLink"] = "https://evil.tiktokcdn.com.example.org/image.jpg"
        with self.assertRaises(ValueError):
            assets(self.url, row, "")

    def test_tiktok_budget_hold(self):
        self.url = "https://www.tiktok.com/@demo/video/123"
        quote = self.post().context["quote"]
        with self.settings(DAILY_SPEND_USD="0.49"):
            self.assertContains(self.post(action="retrieve", quote=quote), "Insufficient available budget")
        self.api.assert_not_called()

    def test_tiktok_provisional_download_bill(self):
        self.url = "https://www.tiktok.com/@demo/video/123"
        quote = self.post().context["quote"]
        counts = {"result": 1, "actor-start": 1}
        run = dict(id="run", status="SUCCEEDED", usageTotalUsd="0.0047", defaultDatasetId="data",
                   chargedEventCounts=counts, accountedChargedEventCounts=counts)
        self.api.side_effect = [{"data": run}, {"data": run}, [dict(id="123", mediaUrls=["video"])]]
        self.assertContains(self.post(action="retrieve", quote=quote), "Waiting for Apify")
        self.assertIsNone(SpendEntry.objects.get().actual)

    @override_settings(PRODUCTION=True, SOFT_LAUNCH=True, APIFY_API_TOKEN="server-fixture")
    def test_production_switch_isolated_from_files(self):
        from media_assets.apify_access import credential
        with patch("pathlib.Path.read_text", side_effect=AssertionError):
            self.assertEqual(credential(), "")
            self.assertEqual(self.post().status_code, 404)
            with self.settings(APIFY_ENABLED=True):
                self.assertEqual(credential(), "server-fixture")
                self.assertTrue(self.post().context["quote"])
                self.assertNotContains(self.client.get("/sources/discovery/"), "Offline samples")
        self.api.assert_not_called()
        self.assertFalse(SpendEntry.objects.exists())
