from decimal import Decimal
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.core.cache import cache
from django.test import TransactionTestCase, override_settings

from accounts.models import User
from media_assets.highlights import parse
from media_assets.models import Source, SpendEntry
from media_assets.sample_results import sample_files


@override_settings(DAILY_SPEND_USD="1", MONTHLY_SPEND_USD="2")
class LiveHighlights(TransactionTestCase):
    def setUp(self):
        cache.clear()
        self.client.force_login(User.objects.create_user("owner", is_owner=True))
        root = Path(self.enterContext(TemporaryDirectory()))
        token = root / "dummy"
        token.write_text("dummy")
        self.enterContext(patch.dict(os.environ, C5_TOKEN_FILE=str(token)))
        self.enterContext(self.settings(PRIVATE_MEDIA_ROOT=root))
        self.send = self.enterContext(patch("media_assets.apify_probe.api"))
        self.read = self.enterContext(patch("media_assets.highlights.api"))
        self.group = dict(recordType="highlight", ownerUsername="demo", highlightId="321",
                          highlightTitle="Summer", coverThumbnailUrl="https://a.cdninstagram.com/test")
        self.item = dict(recordType="story", ownerUsername="demo", highlightId="321", mediaId="42",
                         storyUrl="https://www.instagram.com/stories/demo/42/", mediaType="image",
                         imageUrl="https://a.cdninstagram.com/test", position=1)

    def post(self, **params):
        return self.client.post("/sources/stories/", {"mode": "live", "account": "demo", **params})

    def setup_run(self, rid, event, price, rows):
        counts = {"apify-actor-start": 1, event: 1}
        run = dict(id=rid, status="SUCCEEDED", defaultDatasetId="abc", usageTotalUsd=price,
                   chargedEventCounts=counts, accountedChargedEventCounts=counts)
        self.send.return_value = {"data": {"id": rid}}
        self.read.side_effect = [{"data": run}, rows]

    def test_guards(self):
        quote = self.post().context["quote"]
        self.assertContains(self.post(action="retrieve", quote=quote, account="other"), "Could not verify")
        with self.settings(DAILY_SPEND_USD="0.01"):
            self.assertContains(self.post(action="retrieve", quote=quote), "Insufficient")
        self.send.assert_not_called()
        self.read.assert_not_called()
        self.assertFalse(SpendEntry.objects.exists())

    def test_validation(self):
        for changes in (dict(ownerUsername="other"), dict(highlightId="4"), dict(recordType="post"),
                        dict(imageUrl="https://cdninstagram.com.bad.invalid/a"), dict(mediaId="7")):
            with self.assertRaises(ValueError):
                parse([{**self.item, **changes}], "demo", "321")

    def test_list_then_open(self):
        quote = self.post().context["quote"]
        self.setup_run("list1", "highlight-found", "0.00005", [self.group])
        self.assertContains(self.post(action="retrieve", quote=quote), "Waiting for results")
        self.assertIsNone(SpendEntry.objects.get().actual)
        self.assertFalse(self.send.call_args.args[2]["includeStories"])
        self.setup_run("list1", "highlight-found", "0.00205", [self.group])
        self.assertContains(self.post(action="retrieve", quote=quote), "Summer")
        self.send.assert_called_once()
        self.assertContains(self.post(collection="999"), "Could not verify")
        quote = self.post(collection="321").context["quote"]
        self.setup_run("items1", "story-item", "0.00305", [self.item])
        page = self.post(collection="321", action="retrieve", quote=quote)
        self.assertContains(page, "Photo 1")
        self.assertNotContains(page, "cdninstagram.com")
        self.assertEqual(self.send.call_args.args[2]["highlightIds"], ["321"])
        self.assertNotIn("usernames", self.send.call_args.args[2])
        self.assertEqual(SpendEntry.objects.get(provider_run="items1").actual, Decimal("0.00305"))
        with patch("media_assets.highlights.download") as fetch:
            args = dict(action="import", profile=1, route="review", collection="321")
            self.assertContains(self.post(**args, selected=["42", "42"]), "different items")
            fetch.assert_not_called()
            from profiles.models import Profile
            profile, _ = Profile.objects.get_or_create(pk=1, defaults=dict(name="Test", active=True))
            fetch.return_value = list(sample_files([dict(id="x", title="Test", frames=[1], kind="Photo")]))
            self.assertEqual(self.post(**args, selected=["42"]).status_code, 302)
            self.assertEqual(Source.objects.get().url, self.item["storyUrl"])
        self.assertEqual(self.send.call_count, 2)

    def test_direct_collection_skips_profile_and_reuses_run(self):
        path = "/sources/url/"
        url = "https://www.instagram.com/stories/highlights/321/"
        page = self.client.post(path, {"url": url + "?igsh=discard"})
        self.assertNotContains(page, "discard")
        self.assertContains(page, "Confirm retrieval")
        self.send.assert_not_called()
        self.setup_run("direct1", "story-item", "0.00305", [self.item])
        params = dict(url=url, action="retrieve", quote=page.context["quote"])
        self.assertContains(self.client.post(path, params), "Photo 1")
        self.assertContains(self.client.post(path, params), "@demo")
        self.send.assert_called_once()
        self.assertEqual(self.send.call_args.args[2]["highlightIds"], ["321"])
        self.assertNotIn("usernames", self.send.call_args.args[2])
        self.assertEqual(self.read.call_count, 2)

    def test_story_never_expands_to_profile(self):
        for url in ("https://www.instagram.com/stories/demo/42/",
                    "https://instagram.com/stories/highlights/321/42/",
                    "https://instagram.com.example.org/stories/highlights/321/"):
            page = self.client.post("/sources/url/", dict(url=url))
            self.assertContains(page, "manual import")
        self.send.assert_not_called()
        self.read.assert_not_called()

    def test_current_stories(self):
        from datetime import timedelta
        from django.utils import timezone
        url = "/sources/stories/?tab=current"
        self.assertContains(self.client.get(url), "Review current stories")
        self.assertNotContains(self.client.get("/sources/stories/"), "Review current stories")
        params = dict(account="demo", mode="live")
        review = self.client.post(url, params)
        self.assertContains(review, "0.31105")
        params.update(snapshot=review.context["snapshot"], quote=review.context["quote"], action="retrieve")
        self.assertContains(self.client.post(url, dict(params, account="other")), "Could not verify")
        self.send.assert_not_called()
        row = dict(self.item, highlightId=None, recordType="active_story",
                   expiresAt=(timezone.now() + timedelta(minutes=5)).isoformat())
        expired = dict(row, expiresAt=(timezone.now() - timedelta(minutes=1)).isoformat())
        counts = {"apify-actor-start": 1, "active-story-lookup": 1, "story-item": 2}
        run = dict(id="abc", status="SUCCEEDED", defaultDatasetId="abc", usageTotalUsd="0.01705",
                   chargedEventCounts=counts, accountedChargedEventCounts=counts)
        self.send.return_value = {"data": {"id": "abc"}}
        self.read.side_effect = [{"data": run}, [expired, row]]
        page = self.client.post(url, params)
        self.assertContains(page, "Photo 1")
        self.assertEqual(len(page.context["media"]), 1)
        self.assertContains(self.client.post(url, params), "Photo 1")
        self.assertContains(self.client.post(url, {"account": "demo"}), "Photo 1")
        self.send.assert_called_once()
        body = self.send.call_args.args[2]
        self.assertTrue(body["includeActiveStories"])
        self.assertFalse(body["includeHighlights"])
        self.assertFalse(body["allowCostlyFallback"])
        self.assertEqual(SpendEntry.objects.get().actual, Decimal("0.01705"))
        with patch("media_assets.highlights.timezone.now", return_value=timezone.now() + timedelta(minutes=6)), \
                patch("media_assets.highlights.download") as download:
            stale = self.client.post(url, dict(params, action="import", selected=["42"], profile=1, route="review"))
            self.assertContains(stale, "No available current stories")
            download.assert_not_called()
            self.send.assert_called_once()
