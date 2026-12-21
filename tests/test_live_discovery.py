from datetime import timedelta
from decimal import Decimal
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.core.cache import cache
from django.test import TestCase, TransactionTestCase, override_settings
from django.utils import timezone

from accounts.models import User
from media_assets.account_search import plan
from media_assets.models import Source, SpendEntry
from media_assets.sample_results import sample_files
from media_assets.spending import SpendBlocked, reserve_search


class Search:
    path = "/sources/discovery/"
    data = dict(platform="tiktok", account="@demo", mode="live", kind="all",
                window="7", limit=50, display=10, sort="views")

    def setUp(self):
        cache.clear()
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.token = Path(temp.name) / "dummy"
        self.token.write_text("dummy")
        self.enterContext(patch.dict(os.environ, C5_TOKEN_FILE=str(self.token)))
        self.client.force_login(User.objects.create_user("owner", is_owner=True))
        self.today = timezone.localdate()

    def post(self, **kwargs):
        return self.client.post(self.path, {**self.data, **kwargs})


@override_settings(DAILY_SPEND_USD="1", MONTHLY_SPEND_USD="2")
class SearchBilling(Search, TransactionTestCase):
    @patch("media_assets.account_search.api")
    @patch("media_assets.apify_probe.api")
    def test_quote_submit_pending_settle_replay(self, send, read):
        quote = self.post().context
        self.assertEqual(quote["price"], Decimal("0.251"))
        params = dict(action="search", confirm=quote["confirm"])
        self.assertContains(self.post(account="other", **params), "expired or changed")
        send.assert_not_called()
        self.assertFalse(SpendEntry.objects.exists())
        send.return_value = {"data": {"id": "job1"}}
        counts = {"result": 1}
        run = dict(id="job1", status="SUCCEEDED", chargedEventCounts=counts,
                   accountedChargedEventCounts=counts, usageTotalUsd="0.0047", defaultDatasetId="abc")
        read.return_value = {"data": run}
        self.assertTrue(self.post(**params).context["waiting"])
        self.assertIsNone(SpendEntry.objects.get().actual)
        counts["filter-applied"] = 1
        run["usageTotalUsd"] = "0.006"
        row = dict(authorMeta={"name": "demo"}, id="123", createTimeISO=timezone.now().isoformat(),
                   playCount=3, videoMeta={"coverUrl": "https://example.com/private"})
        read.side_effect = [{"data": run}, [row]]
        response = self.post(**params)
        self.assertNotContains(response, "example.com/private")
        self.assertEqual(response.context["eligible"], 1)
        self.assertEqual(self.post(kind="photos", sort="recent", display=25).context["eligible"], 0)
        self.assertEqual(read.call_count, 3)
        send.assert_called_once()
        self.assertIn("maxItems=50", send.call_args.args[1])
        self.assertFalse(send.call_args.args[2]["shouldDownloadVideos"])
        self.assertEqual(SpendEntry.objects.get().actual, Decimal("0.006"))

    @patch("media_assets.apify_probe.api")
    def test_over_budget_and_historical(self, send):
        quote = self.post(limit=1000).context
        self.assertContains(self.post(limit=1000, action="search", confirm=quote["confirm"]), "Insufficient")
        send.assert_not_called()
        yesterday = self.today - timedelta(days=1)
        with self.assertRaises(SpendBlocked):
            plan("instagram", "demo", yesterday, yesterday, 50)
        self.assertIn("newestPostDate", plan("tiktok", "demo", yesterday, yesterday, 50)[1])


@override_settings(DAILY_SPEND_USD="1", MONTHLY_SPEND_USD="2")
class SearchImport(Search, TestCase):
    @patch("media_assets.discovery_live.download")
    def test_signed_selection_and_order(self, download):
        job, _, _ = plan("instagram", "demo", self.today - timedelta(days=6), self.today, 50)
        reserve_search(job, "instagram", 50)
        photo = dict(type="Image", displayUrl="https://a.cdninstagram.com/img",
                     timestamp=timezone.now().isoformat(), ownerUsername="demo", shortCode="one")
        rows = [photo, dict(photo, shortCode="two", type="Sidecar", childPosts=[photo]*2),
                dict(photo, shortCode="three", type="Sidecar", childPosts=[photo]*21),
                dict(photo, ownerUsername="other", shortCode="wrong"), photo]
        cache.set(f"account:{job}", (rows, Decimal("0.01")))
        response = self.post(platform="instagram")
        self.assertEqual(response.context["eligible"], 3)
        self.assertContains(response, "21 slides")
        args = dict(action="select", platform="instagram", profile=1, route="review",
                    ticket=response.context["ticket"])
        self.post(**args, selected=["three"])
        self.post(**args, selected=["one", "one"])
        download.assert_not_called()
        download.return_value = list(sample_files([dict(id="x", frames=[1, 2, 3], kind="Photo", title="demo")]))
        with self.settings(PRIVATE_MEDIA_ROOT=self.token.parent):
            self.assertEqual(self.post(**args, selected=["one", "two"]).status_code, 302)
        self.assertEqual(list(Source.objects.order_by("pk").values_list("position", flat=True)), [1, 1, 2])
        self.assertEqual(Source.objects.filter(url__endswith="/two/").count(), 2)
        self.assertFalse(Source.objects.filter(uses__isnull=False).exists())

    @patch("media_assets.account_search.api")
    def test_history_and_access_guards(self, read):
        yesterday = self.today - timedelta(days=1)
        self.assertContains(self.post(platform="instagram", window="custom", start=yesterday, end=yesterday), "ending today")
        self.client.logout()
        self.assertEqual(self.post().status_code, 302)
        read.assert_not_called()

    def test_historical_boundaries_in_eastern_time(self):
        from datetime import date
        from media_assets.discovery_live import result_rows

        for day, first, last in [(date(2025, 3, 9), "05", "03"), (date(2025, 11, 2), "04", "04")]:
            _, body, _ = plan("tiktok", "demo", day, day, 50)
            start = f"{day}T{first}:00:00Z"
            end = f"{day + timedelta(days=1)}T{last}:59:59Z"
            self.assertEqual(body["oldestPostDateUnified"], start)
            self.assertEqual(body["newestPostDate"], end)
            records = [dict(authorMeta={"name": "demo"}, id=str(i), createTimeISO=stamp)
                       for i, stamp in enumerate([f"{day}T03:59:59Z", start, end,
                                                  f"{day + timedelta(days=1)}T05:00:00Z"])]
            matches = result_rows(records, dict(self.data, account="demo"), day, day)
            self.assertEqual([r["id"] for r in matches], ["2", "1"])
            response = self.post(window="custom", start=day, end=day)
            self.assertTrue(response.context["confirm"])

    @patch("media_assets.highlights.download")
    def test_instagram_preview_is_private_and_on_demand(self, download):
        job, _, _ = plan("instagram", "demo", self.today - timedelta(days=6), self.today, 50)
        reserve_search(job, "instagram", 50)
        video = dict(type="Video", videoUrl="https://a.cdninstagram.com/clip",
                     timestamp=timezone.now().isoformat(), ownerUsername="demo", shortCode="clip")
        cache.set(f"account:{job}", ([video], Decimal("0.01")))
        page = self.post(platform="instagram")
        self.assertContains(page, 'preload="none"')
        self.assertNotContains(page, "cdninstagram.com")
        download.assert_not_called()
        key = page.context["posts"][0]["clip"]
        url = f"/sources/stories/video/{key}/"
        from django.core.files.uploadedfile import SimpleUploadedFile
        from media_assets.videos import sample_clip
        clip = sample_clip()
        download.return_value = [SimpleUploadedFile("preview.mp4", clip, "video/mp4")]
        playback = self.client.get(url, HTTP_RANGE="bytes=0-15")
        self.assertEqual(playback.status_code, 206)
        self.assertEqual(playback.content, clip[:16])
        download.assert_called_once_with([(video["videoUrl"], True)])
        cache.clear()
        self.assertEqual(self.client.get(url).status_code, 404)
        download.assert_called_once()
        self.assertFalse(Source.objects.exists())


@override_settings(DAILY_SPEND_USD="1", MONTHLY_SPEND_USD="2")
class SelectedTikTokClip(Search, TransactionTestCase):
    @patch("media_assets.discovery_live.staged", return_value=None)
    @patch("media_assets.discovery_live.download")
    @patch("media_assets.apify_probe.api")
    def test_confirm_poll_import_and_replay(self, api, download, staged):
        from django.core.files.uploadedfile import SimpleUploadedFile
        from media_assets.spending import reconcile
        from media_assets.videos import sample_clip

        from profiles.models import Profile
        Profile.objects.get_or_create(pk=1, defaults={"name": "Test model"})
        self.enterContext(self.settings(PRIVATE_MEDIA_ROOT=self.token.parent / "private"))
        job, _, _ = plan("tiktok", "demo", self.today - timedelta(days=6), self.today, 50)
        reserve_search(job, "tiktok", 50, dated=True)
        reconcile(job, "succeeded", "0.01")
        rows = [dict(authorMeta={"name": "demo"}, id=str(i), createTimeISO=timezone.now().isoformat(),
                     playCount=i) for i in (123, 456)]
        cache.set(f"account:{job}", (rows, Decimal("0.01")))
        grid = self.post()
        args = dict(selected=["123"], ticket=grid.context["ticket"], profile=1, route="review")
        review = self.post(action="select", **args)
        url = "https://www.tiktok.com/@demo/video/123"
        self.assertEqual(review.context["clip_url"], url)
        confirm = dict(action="retrieve", quote=review.context["clip"]["quote"], clip_url=url)
        self.post(**dict(args, selected=["456"]), **confirm)
        api.assert_not_called()
        download.assert_not_called()
        run = dict(id="single", status="RUNNING")
        api.side_effect = [{"data": run}, {"data": run}]
        self.assertContains(self.post(**args, **confirm), "Check clip and continue")
        self.assertEqual(api.call_args_list[0].args[2]["postURLs"], [url])
        self.assertFalse(Source.objects.exists())
        counts = {"result": 1, "video-download": 1}
        run.update(status="SUCCEEDED", defaultDatasetId="sample", defaultKeyValueStoreId="files",
                   usageTotalUsd="0.006", chargedEventCounts=counts, accountedChargedEventCounts=counts)
        link = "https://api.apify.com/v2/key-value-stores/files/records/example.mp4"
        api.side_effect = [{"data": run}, [dict(id="123", webVideoUrl=url, mediaUrls=[link])]]
        download.return_value = [SimpleUploadedFile("test.mp4", sample_clip(), "video/mp4")]
        self.assertRedirects(self.post(action="select", **args), "/sources/", fetch_redirect_response=False)
        self.assertContains(self.post(**args, **confirm), "Already saved")
        download.assert_called_once_with([(link, True)])
        self.assertEqual(api.call_count, 4)
        source = Source.objects.get()
        self.assertEqual((source.url, source.profile_id, source.route), (url, 1, "review"))
        self.assertFalse(source.uses.exists())
        self.assertEqual(SpendEntry.objects.get(provider_run="single").actual, Decimal("0.006"))


class SampleComparison(TestCase):
    def test_sample_thresholds_and_format_boundaries(self):
        from media_assets.discovery_live import compare_sample
        from media_assets.discovery import rank
        rows = [dict(kind="Video", views=10, used=True) for _ in range(29)]
        self.assertFalse(compare_sample(rows, "views"))
        leader = dict(kind="Video", views=90, used=False)
        photo = dict(kind="Photo", views=5000, used=True)
        rows += [leader, photo]
        self.assertFalse(compare_sample(rows, "recent"))
        self.assertTrue(compare_sample(rows, "views"))
        self.assertNotIn("comparison", photo)
        self.assertEqual(rank(rows, "views", 10, True), [leader])
        self.assertEqual(leader["comparison"]["multiple"], 9)
        self.assertEqual(leader["comparison"]["count"], 30)

    def test_missing_values_and_zero_median(self):
        from media_assets.discovery_live import compare_sample
        rows = [dict(kind="Photo", likes=0) for _ in range(32)]
        self.assertFalse(compare_sample(rows, "likes"))
        for row in rows:
            row["likes"] = 11
        rows.extend(dict(kind="Photo", likes=None) for _ in range(9))
        self.assertFalse(compare_sample(rows, "likes"))
        self.assertTrue(compare_sample(rows[:-1], "likes"))
        self.assertNotIn("comparison", rows[-2])
