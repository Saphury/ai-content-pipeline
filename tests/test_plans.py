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
