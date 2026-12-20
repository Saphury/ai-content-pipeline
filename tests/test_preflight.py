from datetime import datetime, timezone
from types import SimpleNamespace
from django.test import SimpleTestCase

from publishing.preflight import FORMATS, NotReady, checked_account, future_instant, instagram_options


class PublishingChecks(SimpleTestCase):
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)

    def test_exact_instants_and_dst(self):
        for day, utc_hour in (("01-07", 17), ("07-07", 16)):
            wall = datetime.fromisoformat(f"2026-{day}T12:00")
            instant = future_instant(wall, self.now)
            self.assertEqual(instant.hour, utc_hour)
            with self.assertRaises(NotReady):
                future_instant(wall, instant)
        for stamp in ("2026-03-08T02:30", "2026-11-01T01:30", "2025-12-31T12:00"):
            with self.assertRaises(NotReady):
                future_instant(datetime.fromisoformat(stamp), self.now)

    def test_exact_account(self):
        mapping = SimpleNamespace(profile=SimpleNamespace(active=True), zernio_profile="one", account="two")
        account = dict(id="two", profileId="one", username="test", platform="instagram",
                       status="connected", platformStatus="active", isActive=True, isEnabled=True,
                       parkedAt=None, needsReconnection=False, rateLimitedUntil=None)
        self.assertEqual(checked_account(mapping, account, self.now), "test")
        for key in account:
            missing = account.copy()
            del missing[key]
            with self.assertRaises(NotReady, msg=key):
                checked_account(mapping, missing, self.now)
        for change in (dict(id="three"), dict(profileId="other"), dict(platform="tiktok"),
                       dict(needsReconnection=True), dict(status="disconnected"), dict(isEnabled=False),
                       dict(platformStatus="restricted"), dict(rateLimitedUntil="2026-01-02T03:00Z")):
            with self.assertRaises(NotReady):
                checked_account(mapping, account | change, self.now)

    def test_formats_and_disclosure(self):
        photo = dict(mime="image/png", size=8000)
        video = dict(mime="video/mp4", size=700000, duration="5.2")
        def plan(kind, items, text="", ai=True, allowed=FORMATS):
            return instagram_options(kind, items, text, ai, generated=True, eligible=allowed)
        self.assertEqual(plan("photo", [photo]), dict(isAiGenerated=True))
        self.assertEqual(plan("carousel", [photo, video]), dict(isAiGenerated=True))
        self.assertEqual(plan("reel", [video]), dict(isAiGenerated=True))
        self.assertEqual(plan("trial", [video])["trialParams"]["graduationStrategy"], "MANUAL")
        self.assertEqual(plan("story", [video])["contentType"], "story")
        for args in (("trial", [video], "", True, {"reel"}), ("carousel", [photo]),
                     ("story", [video], "caption"), ("photo", [video]), ("reel", [photo]),
                     ("story", [video | {"duration": "60.5"}]), ("carousel", [photo]*21),
                     ("photo", [photo], "", False), ("photo", [photo], "x"*2201)):
            with self.assertRaises(NotReady):
                plan(*args)
