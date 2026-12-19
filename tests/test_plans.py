from django.test import Client, TestCase

from accounts.models import User


class Plans(TestCase):
    url = "/sources/plan/"

    def setUp(self):
        self.client.force_login(User.objects.create_user("owner", is_owner=True))

    def plan(self, **changes):
        values = dict(feed="instagram", target="@example", window="all", limit=50, sort="recent")
        return self.client.post(self.url, {**values, **changes})

    def test_rates(self):
        self.assertContains(self.plan(), "$0.1350")
        self.assertContains(self.plan(feed="tiktok"), "$0.1860")
        self.assertContains(self.plan(feed="reels"), "$0.1310")
        self.assertContains(self.plan(target="https://www.instagram.com/p/abc/"), "$0.0027")
        self.assertContains(self.plan(feed="tiktok", target="https://tiktok.com/@sample/video/123"), "$0.0047")

    def test_bounds(self):
        for change in [dict(limit=501), dict(window="custom"), dict(feed="stories"),
                       dict(feed="highlights"), dict(target="https://instagram.com.fake/p/post/"),
                       dict(target="http://localhost/"), dict(target="https://instagram.com/p/abc/?q=1")]:
            self.assertNotIn("estimate", self.plan(**change).context)

    def test_private(self):
        self.assertRedirects(Client().get(self.url), "/login/")
        self.assertIn("no-store", self.client.get(self.url)["Cache-Control"])

    def test_preview_bounds_and_order(self):
        def rows(**kwargs):
            return self.plan(**kwargs).context["samples"]
        self.assertEqual([r["likes"] for r in rows(sort="likes")], [230, 163, 54, 0])
        self.assertEqual([r["views"] for r in rows(feed="reels", sort="views")], [3200, 900, 400, None])
        self.assertEqual(len(rows(window="7")), 1)
        self.assertEqual(rows(window="custom", start="2000-01-01", end="2000-01-02"), [])
        self.assertEqual(rows()[1]["frames"], (1, 2, 3))
        post = rows(feed="tiktok", target="https://tiktok.com/@sample/photo/123")
        self.assertEqual([r["kind"] for r in post], ["Photo post"])
        self.assertEqual(len(rows(feed="tiktok", window="30")), 3)

    def test_sample_import(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from media_assets.models import Source
        root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(self.settings(PRIVATE_MEDIA_ROOT=root))
        data = dict(action="import", profile=1, route="review")
        for selection in ([], ["unknown"], ["ig-0-1"] * 2):
            self.assertContains(self.plan(**data, selected=selection), "distinct previews")
        data["selected"] = ["ig-0-0", "ig-0-1"]
        with self.settings(PRODUCTION=True):
            self.assertNotIn("destination", self.plan(**data).context)
        self.plan(**{**data, "profile": 2})
        self.assertFalse(Source.objects.exists())
        self.assertRedirects(self.plan(**data), "/sources/")
        self.assertEqual(Source.objects.filter(cover=None).count(), 2)
        cover = Source.objects.get(original__filename="simulated-ig-0-1-1.png")
        self.assertEqual(list(cover.slides.order_by("position").values_list("position", flat=True)), [2, 3])
        self.assertEqual((cover.platform, cover.route, cover.profile_id), ("instagram", "review", 1))
        self.assertFalse(cover.uses.exists())
        self.assertContains(self.plan(**data), "already saved")
        self.assertEqual(Source.objects.count(), 4)
        self.assertRedirects(self.plan(feed="tiktok", action="import", profile=1, route="generate",
                                      selected=["tt-0", "tt-1"]), "/sources/")
        self.assertTrue(Source.objects.get(platform="tiktok", original__content_type="video/mp4").original.duration_ms)

    def test_direct_reel_estimate(self):
        result = self.plan(feed="reels", target="https://www.instagram.com/reels/example/")
        self.assertEqual(result.context["actor"], "apify/instagram-scraper")
        self.assertContains(result, "$0.0027")
        self.assertEqual(self.plan(feed="reels").context["actor"], "apify/instagram-reel-scraper")
