from pathlib import Path
from tempfile import TemporaryDirectory
from django.test import TestCase, Client
from accounts.models import User
from media_assets.models import Source, SourceUse, DirectReview, SpendEntry
from media_assets.storage import private_store
from .test_media import image, picture


class DirectReviewTests(TestCase):
    def setUp(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(self.settings(PRIVATE_MEDIA_ROOT=root))
        self.owner = User.objects.create_user("owner", is_owner=True)
        self.client.force_login(self.owner)
        response = self.client.post("/sources/", dict(profile=1, platform="manual", route="review",
            mode="carousel", image=[image(picture(size=(i, 40))) for i in (50, 60, 70)]))
        self.assertEqual(response.status_code, 302)
        self.root = Source.objects.get(cover=None)
        self.assertEqual(self.root.collection_size, 3)

    def ticket(self):
        return self.client.get("/review/").context["direct"][0].ticket

    def submit(self, token, decision="approved"):
        return self.client.post("/review/", {"direct": token, "decision": decision})

    def test_approved_once(self):
        token = self.ticket()
        self.assertFalse(SourceUse.objects.exists())
        self.assertEqual(self.submit(token).status_code, 302)
        self.assertEqual(self.submit(token).status_code, 302)
        self.assertEqual(DirectReview.objects.count(), 1)
        event = SourceUse.objects.get()
        self.assertEqual(event.source, self.root)
        self.assertEqual(event.phase, "review")
        self.assertEqual(self.submit(token, "rejected").status_code, 409)
        self.assertEqual(self.submit(self.ticket(), "rejected").status_code, 302)
        self.assertContains(self.client.get("/review/?status=rejected"), "Approve carousel")
        self.assertEqual(self.submit(self.ticket()).status_code, 302)
        self.assertEqual(SourceUse.objects.count(), 1)
        self.assertEqual(DirectReview.objects.count(), 3)
        self.assertFalse(SpendEntry.objects.exists())

    def test_missing_slide(self):
        token = self.ticket()
        private_store().remove(self.root.slides.first().original.object_key)
        self.assertEqual(self.submit(token).status_code, 503)
        self.assertFalse(DirectReview.objects.exists())
        self.assertFalse(SourceUse.objects.exists())

    def test_incomplete_order(self):
        token = self.ticket()
        self.root.slides.filter(position=3).update(position=4)
        self.assertContains(self.client.get("/review/"), "Incomplete collection")
        self.assertEqual(self.submit(token).status_code, 404)
        self.assertFalse(SourceUse.objects.exists())

    def test_access_and_filters(self):
        token = self.ticket()
        self.assertEqual(self.submit(token+"x").status_code, 409)
        self.assertEqual(self.submit(token, "publish").status_code, 400)
        self.assertEqual(self.submit(token, "rejected").status_code, 302)
        self.assertFalse(SourceUse.objects.exists())
        for query in ("kind=generated", "job=bad", "model=3", "status=approved"):
            self.assertNotContains(self.client.get("/review/?"+query), "Approve carousel")
        self.assertEqual(Client().get("/review/").status_code, 302)
        with self.settings(PRODUCTION=True):
            self.assertEqual(self.submit(token).status_code, 404)
        self.client.force_login(User.objects.create_user("other", is_staff=True))
        self.assertEqual(self.submit(token).status_code, 403)

    def test_library_and_export_require_current_whole_approval(self):
        from media_assets.models import MediaExport
        self.assertNotContains(self.client.get("/library/"), "Preview and export")
        self.submit(self.ticket())
        approval = DirectReview.objects.get()
        url = f"/library/direct/{approval.pk}/"
        self.assertContains(self.client.get("/library/"), url)
        page = self.client.get(url, {"ratio": "9:16", "framing": "crop"})
        self.assertContains(page, 'data-ratio="9/16"', count=3)
        params = dict(ratio="9:16", framing="crop", ticket=page.context["ticket"])
        self.assertEqual(self.client.post(url, dict(params, framing="fit")).status_code, 409)
        self.assertFalse(MediaExport.objects.exists())
        for _ in range(2):
            self.assertEqual(self.client.post(url, params).status_code, 302)
        self.assertEqual(MediaExport.objects.get().status, "queued")
        self.submit(self.ticket(), "pending")
        self.assertEqual(self.client.post(url, params).status_code, 404)
        self.assertNotContains(self.client.get("/library/"), url)
        self.assertEqual(SourceUse.objects.count(), 1)
