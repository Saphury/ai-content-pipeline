from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.core.cache import cache
from django.test import TestCase

from accounts.models import User
from media_assets.discovery import examples, rank, retrieve
from media_assets.models import Source, SpendEntry


class DiscoveryTests(TestCase):
    url = "/sources/discovery/"

    def setUp(self):
        self.client.force_login(User.objects.create_user("owner", is_owner=True))
        self.data = dict(platform="instagram", account="@demo", kind="all", limit=1000,
                         display=10, window="all", sort="recent")

    def test_october_before_limit_then_rank(self):
        first = date(2026, 10, 1)
        rows = [dict(recent=first + timedelta(days=i // 10), likes=400-i, used=False)
                for i in range(400)]
        sample = retrieve(rows, first, date(2026, 10, 31), 200)
        self.assertEqual(len(sample), 200)
        self.assertEqual(sample[0]["recent"].day, 31)
        best = rank(sample, "likes", 25, False)
        self.assertEqual(len(best), 25)
        self.assertEqual(best[0]["recent"].day, 12)

    def test_local_changes_reuse_sample(self):
        cache.clear()
        with patch("media_assets.discovery.examples", wraps=examples) as fetch:
            response = self.client.post(self.url, self.data)
            self.assertContains(response, "Previously used")
            self.assertEqual(response.context["retrieved"], 8)
            response = self.client.post(self.url, dict(self.data, account="https://instagram.com/demo/",
                                                       display=25, sort="comments", hide_used="on"))
            self.assertEqual(fetch.call_count, 1)
            self.assertEqual([r["comments"] for r in response.context["samples"]], [7, 7, 3, 3, 2, 2])
            self.client.post(self.url, dict(self.data, limit=50))
            self.assertEqual(fetch.call_count, 2)
        self.assertFalse(SpendEntry.objects.exists())

    def test_invalid_scope_and_access(self):
        for change in (dict(limit=10), dict(window="custom"), dict(display=100),
                       dict(account="https://instagram.com/p/xyz/"), dict(account="https://tiktok.com/@demo")):
            self.assertNotIn("samples", self.client.post(self.url, dict(self.data, **change)).context)
        self.client.logout()
        self.assertRedirects(self.client.get(self.url), "/login/")

    def test_selected_only(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        with self.settings(PRIVATE_MEDIA_ROOT=root):
            data = dict(self.data, platform="tiktok", kind="photos", account="https://tiktok.com/@demo",
                        selected=["tt-1"], action="import", profile=1, route="review")
            self.assertRedirects(self.client.post(self.url, data), "/sources/")
            self.assertEqual(Source.objects.count(), 3)
            cover = Source.objects.get(cover=None)
            self.assertFalse(cover.uses.exists())
            self.assertEqual(cover.route, "review")
