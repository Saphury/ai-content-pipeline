from django.test import SimpleTestCase

from .apify_probe import payload
from .sourcing import PlanForm
from .spending import SpendBlocked


class StoryScopeTests(SimpleTestCase):
    def test_individual_story_never_becomes_a_profile_search(self):
        for feed in ("stories", "instagram", "reels"):
            with self.subTest(feed=feed):
                url = "https://www.instagram.com/stories/example/123456789/?igsh=sample"
                form = PlanForm(dict(feed=feed, target=url, limit=500, sort="recent", window="all"))
                self.assertFalse(form.is_valid())
                self.assertIn("No account search", str(form.non_field_errors()))
                with self.assertRaises(SpendBlocked):
                    payload(feed, url)
