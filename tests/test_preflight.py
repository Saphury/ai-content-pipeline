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
        mapping = SimpleNamespace(profile=SimpleNamespace(active=True), creator="one",
                                  instagram="two", tiktok="three", facebook="4")
        for platform in ("instagram", "tiktok", "facebook"):
            expected = getattr(mapping, platform)
            account = dict(username=expected, reauth_required=False)
            remote = dict(username="one", social_accounts={platform: account})
            self.assertEqual(checked_account(mapping, remote, platform), expected)
            for bad in (None, "", {}, {"username": expected}, account | dict(username="other"),
                        account | dict(reauth_required=True)):
                with self.assertRaises(NotReady):
                    checked_account(mapping, remote | dict(social_accounts={platform: bad}), platform)
            for bad in ({}, remote | dict(username="other"), remote | dict(social_accounts=None)):
                with self.assertRaises(NotReady):
                    checked_account(mapping, bad, platform)
        mapping.profile.active = False
        with self.assertRaises(NotReady):
            checked_account(mapping, remote, platform)

    def test_formats_and_disclosure(self):
        photo = dict(mime="image/png", size=8000)
        video = dict(mime="video/mp4", size=700000, duration="5.2")
        def plan(kind, items, text="", ai=True, allowed=FORMATS):
            return instagram_options(kind, items, text, ai, generated=True, eligible=allowed)
        self.assertEqual(plan("photo", [photo]), dict(is_ai_generated=True))
        self.assertEqual(plan("carousel", [photo, video]), dict(is_ai_generated=True))
        self.assertEqual(plan("reel", [video]), dict(is_ai_generated=True))
        self.assertEqual(plan("trial", [video])["share_mode"], "TRIAL_REELS_DONT_SHARE_TO_FOLLOWERS")
        self.assertEqual(plan("story", [video])["media_type"], "STORIES")
        for args in (("trial", [video], "", True, {"reel"}), ("carousel", [photo]),
                     ("story", [video], "caption"), ("photo", [video]), ("reel", [photo]),
                     ("story", [video | {"duration": "60.5"}]), ("carousel", [photo]*21),
                     ("photo", [photo], "", False), ("photo", [photo], "x"*2201)):
            with self.assertRaises(NotReady):
                plan(*args)


class UploadPostPlans(SimpleTestCase):
    def setUp(self):
        from uuid import uuid4
        self.now = PublishingChecks.now
        self.intent = uuid4()
        self.mapping = SimpleNamespace(profile_id=1, profile=SimpleNamespace(active=True),
                                       creator="creator", instagram="ig", tiktok="tt", facebook="123")
        self.remote = dict(username="creator", social_accounts={
            name: dict(username=getattr(self.mapping, name), reauth_required=False)
            for name in ("instagram", "tiktok", "facebook")})
        self.photo = dict(mime="image/jpeg", size=1234)
        self.video = dict(mime="video/mp4", duration=10)
        self.draft = SimpleNamespace(profile_id=1, caption="hello", disclosure=True, kind="reel",
                                     batch=SimpleNamespace(files=[self.video], candidate_id=1),
                                     proposed_at=None)

    def plan(self, platform="instagram"):
        from publishing.upload_post import upload_plan
        return upload_plan(self.draft, self.mapping, self.remote, platform, self.intent,
                           self.now, eligible=FORMATS, privacy="SELF_ONLY")

    def test_intent_and_destinations(self):
        from uuid import uuid4
        first = self.plan()
        self.assertEqual(first, self.plan())
        self.assertEqual(first["path"], "/api/upload")
        self.assertEqual(first["headers"]["Idempotency-Key"], first["fields"]["request_id"])
        self.assertNotEqual(first["headers"], self.plan("tiktok")["headers"])
        self.assertEqual(self.plan("tiktok")["fields"]["privacy_level"], "SELF_ONLY")
        self.assertEqual(self.plan("facebook")["fields"]["facebook_page_id"], "123")
        self.assertTrue(self.plan("facebook")["fields"]["facebook_is_ai_generated"])
        self.intent = uuid4()
        self.assertNotEqual(first["headers"], self.plan()["headers"])
        self.mapping.profile_id = 3
        with self.assertRaises(NotReady):
            self.plan()

    def test_unsupported_disclosures_and_mixed_media(self):
        self.draft.kind = "carousel"
        self.draft.batch.files = [self.photo, self.video]
        self.assertEqual(self.plan()["file_field"], "photos[]")
        for destination in ("facebook", "tiktok"):
            with self.assertRaises(NotReady):
                self.plan(destination)
        self.draft.batch.files = [self.photo] * 2
        self.assertEqual(self.plan("tiktok")["path"], "/api/upload_photos")
        with self.assertRaises(NotReady):
            self.plan("facebook")

    def test_schedule_and_followup(self):
        from datetime import timedelta
        from publishing.upload_post import followup_plan
        later = self.now + timedelta(days=2)
        self.draft.proposed_at = later
        fields = self.plan()["fields"]
        self.assertNotIn("async_upload", fields)
        change = followup_plan("reschedule", "job", when=later, now=self.now)
        self.assertEqual(change["json"]["scheduled_date"], fields["scheduled_date"])
        self.assertEqual(change["method"], "PATCH")
        self.assertEqual(followup_plan("cancel", "job")["method"], "DELETE")
        for key in ("job_id", "request_id"):
            self.assertEqual(followup_plan(key, "id")["path"], "/api/uploadposts/status?" + key + "=id")
        with self.assertRaises(NotReady):
            followup_plan("cancel", "../other")
        for bad in (self.now, self.now + timedelta(days=366)):
            self.draft.proposed_at = bad
            with self.assertRaises(NotReady):
                self.plan()
