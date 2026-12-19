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
