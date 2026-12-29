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

    def queue(self):
        from media_assets.models import MediaExport
        self.submit(self.ticket())
        url = f"/library/direct/{DirectReview.objects.first().pk}/"
        self.client.post(url, dict(ticket=self.client.get(url).context["ticket"], ratio="original", framing="fit"))
        return MediaExport.objects.get()

    def test_worker_delivery_and_revocation(self):
        from media_assets.export_worker import run_next
        batch = self.queue()
        self.assertEqual(run_next().status, "ready")
        self.assertIsNone(run_next())
        batch.refresh_from_db()
        self.assertEqual(len(batch.files), 3)
        self.assertContains(self.client.get("/library/"), f"/exports/{batch.pk}/collection/")
        for i, row in enumerate(batch.files, 1):
            url = f"/exports/{batch.pk}/{i}/"
            original = Source.objects.get(position=i).original
            self.assertNotEqual(row["key"], original.object_key)
            self.assertEqual(row["mime"], "image/jpeg")
            self.assertEqual(self.client.get(url).content, private_store().read(row["key"]))
            self.assertEqual(Client().get(url).status_code, 302)
        self.submit(self.ticket(), "rejected")
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_ordered_collection_download(self):
        from io import BytesIO
        from zipfile import ZipFile
        from media_assets.export_worker import run_next
        batch = self.queue()
        url = f"/exports/{batch.pk}/collection/"
        self.assertEqual(self.client.get(url).status_code, 404)
        batch = run_next()
        self.assertEqual(Client().get(url).status_code, 302)
        response = self.client.get(url)
        self.assertIn("no-store", response["Cache-Control"])
        with ZipFile(BytesIO(b"".join(response.streaming_content))) as files:
            self.assertEqual([n[:2] for n in files.namelist()], ["01", "02", "03"])
            for name, row in zip(files.namelist(), batch.files):
                self.assertEqual(files.read(name), private_store().read(row["key"]))
        private_store().remove(batch.files[-1]["key"])
        self.assertEqual(self.client.get(url).status_code, 503)
        self.submit(self.ticket(), "rejected")
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_partial_failure_releases_nothing(self):
        from media_assets.export_worker import run_next
        batch = self.queue()
        private_store().remove(self.root.slides.get(position=2).original.object_key)
        self.assertEqual(run_next().status, "failed")
        self.assertEqual(self.client.get(f"/exports/{batch.pk}/1/").status_code, 404)
        batch.refresh_from_db()
        self.assertFalse(batch.files)

    def test_reset_while_queued(self):
        from media_assets.export_worker import run_next
        self.queue()
        self.submit(self.ticket(), "pending")
        self.assertEqual(run_next().status, "canceled")

    def test_exact_permutation_only(self):
        ids = list(Source.objects.order_by("position").values_list("pk", flat=True))
        ticket = self.ticket()
        for order in (ids[:2], ids[:2]+ids[:1], ids+[999]):
            response = self.client.post("/review/", dict(direct=ticket, decision="approved", order=order))
            self.assertEqual(response.status_code, 400)
        self.assertFalse(DirectReview.objects.exists())
        self.client.post("/review/", dict(direct=ticket, decision="approved", order=ids[::-1]))
        self.assertEqual([row[0] for row in DirectReview.objects.get().manifest], ids[::-1])
        self.assertEqual(list(Source.objects.order_by("position").values_list("pk", flat=True)), ids)

    def test_preview_is_bound_to_approved_copy(self):
        from media_assets.export_worker import run_next
        self.queue()
        batch = run_next()
        url = f"/exports/{batch.pk}/1/?preview=1"
        self.assertIn("inline", self.client.get(url)["Content-Disposition"])
        self.assertEqual(Client().get(url).status_code, 302)
        batch.files[0] = batch.files[1]
        batch.save(update_fields=["files"])
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_repaired_retry_preserves_attempt_and_never_duplicates(self):
        from media_assets.export_worker import run_next
        batch = self.queue()
        store = private_store()
        second = self.root.slides.get(position=2).original
        original = store.read(second.object_key)
        store.remove(second.object_key)
        self.assertEqual(run_next().status, "failed")
        url = f"/library/direct/{batch.direct_id}/"
        failed = self.client.get(url).context["batches"][0]
        retry = dict(ratio="original", framing="fit", retry=failed.retry)
        store.put(second.object_key, original, second.content_type)
        self.assertEqual(self.client.post(url, retry).status_code, 302)
        self.assertEqual(self.client.post(url, retry).status_code, 409)
        finished = run_next()
        self.assertEqual(finished.status, "ready")
        self.assertEqual(len(finished.failures), 1)
        self.assertIsNone(run_next())
        self.assertEqual(SourceUse.objects.count(), 1)
        self.assertFalse(SpendEntry.objects.exists())

    def test_interruption_before_commit_reuses_verified_private_copies(self):
        from unittest.mock import patch
        from media_assets.export_worker import run_next
        from media_assets.models import MediaExport
        batch = self.queue()
        with patch.object(MediaExport, "save", side_effect=InterruptedError), self.assertRaises(InterruptedError):
            run_next()
        batch.refresh_from_db()
        self.assertEqual(batch.status, "queued")
        self.assertEqual(self.client.get(f"/exports/{batch.pk}/1/").status_code, 404)
        self.assertEqual(run_next().status, "ready")
        self.assertIsNone(run_next())

    def test_interrupted_write_leaves_no_visible_final_key(self):
        from unittest.mock import patch
        from media_assets.storage import StorageError
        store = private_store()
        key = "media/" + "a" * 32
        with patch("media_assets.storage.os.fsync", side_effect=OSError), self.assertRaises(StorageError):
            store.put(key, b"partial", "image/png")
        self.assertFalse((store.root / key).exists())
        store.put(key, b"complete", "image/png")
        self.assertEqual(store.read(key), b"complete")

    def test_local_draft_bound_to_approved_collection(self):
        from media_assets.export_worker import run_next
        from publishing.models import Draft
        self.queue()
        batch = run_next()
        path = f"/drafts/new/{batch.pk}/"
        page = self.client.get(path)
        self.assertEqual(page.status_code, 200)
        data = dict(ticket=page.context["ticket"], kind="carousel", caption="<script>hi</script>",
                    disclosure="no", proposed_at="2040-07-01T11:30", profile=3, account="other")
        self.assertEqual(self.client.post(path, data | dict(ticket="tamper")).status_code, 409)
        self.assertEqual(self.client.post(path, data | dict(kind="photo")).status_code, 200)
        self.assertFalse(Draft.objects.exists())
        for _ in range(2):
            self.assertRedirects(self.client.post(path, data), "/drafts/")
        draft = Draft.objects.get()
        self.assertEqual(draft.profile, self.root.profile)
        self.assertEqual(draft.batch, batch)
        self.assertEqual(draft.proposed_at.hour, 15)
        self.assertContains(self.client.get("/drafts/"), "&lt;script&gt;")
        self.assertEqual(Client().get(path).status_code, 302)
        with self.settings(PRODUCTION=True):
            self.assertEqual(self.client.get(path).status_code, 404)
            self.assertEqual(self.client.get("/drafts/").status_code, 404)
        self.submit(self.ticket(), "pending")
        self.assertEqual(self.client.post(path, data).status_code, 404)
        self.assertContains(self.client.get("/drafts/"), "Media unavailable")
        self.assertFalse(SpendEntry.objects.exists())
        self.assertEqual(SourceUse.objects.count(), 1)

    def test_corrupted_copy_blocks_local_draft(self):
        from media_assets.export_worker import run_next
        from publishing.models import Draft
        self.queue()
        batch = run_next()
        path = f"/drafts/new/{batch.pk}/"
        ticket = self.client.get(path).context["ticket"]
        private_store().remove(batch.files[-1]["key"])
        self.assertEqual(self.client.post(path, dict(ticket=ticket, kind="carousel", disclosure="yes")).status_code, 503)
        self.assertFalse(Draft.objects.exists())

    def test_only_shared_and_destination_captions_available(self):
        from media_assets.export_worker import run_next
        from publishing.models import Caption
        self.queue()
        batch = run_next()
        for scope in (None, 1, 3):
            Caption.objects.create(owner=self.owner, profile_id=scope, title="Demo", body=f"caption-{scope}")
        response = self.client.get(f"/drafts/new/{batch.pk}/")
        self.assertContains(response, "caption-None")
        self.assertContains(response, "caption-1")
        self.assertNotContains(response, "caption-3")

    def test_soft_launch_r2_delivery(self):
        from media_assets import dispatch, export_worker
        from tests.r2_fixture import simulate_bucket
        simulate_bucket(self)
        self.enterContext(self.settings(PRODUCTION=True, PRIVATE_R2=(), KIE_GENERATION_ENABLED=True))
        self.assertFalse(dispatch.enabled())
        with self.assertRaises(PermissionError):
            export_worker.run_next()
        with self.settings(SOFT_LAUNCH=True):
            self.assertTrue(dispatch.enabled())
            self.assertEqual(self.client.get("/create/image/").status_code, 200)
            self.assertEqual(self.client.get("/drafts/").status_code, 404)
            self.test_worker_delivery_and_revocation()

    def test_local_calendar(self):
        from datetime import datetime, UTC
        from media_assets.export_worker import run_next
        from publishing.models import Draft

        self.queue()
        batch = run_next()
        url = "/drafts/calendar/?day=2026-03-08"
        for i, instant in enumerate([None, "2026-03-09T03:59", "2026-03-09T03:59", "2026-03-09T04:00"]):
            Draft.objects.create(owner=self.owner, profile=self.root.profile, batch=batch,
                kind="carousel", disclosure=False, caption=f"test-{i}", fingerprint=str(i)*64,
                proposed_at=datetime.fromisoformat(instant).replace(tzinfo=UTC) if instant else None)
        page = self.client.get(url)
        self.assertContains(page, "11:59 PM EDT", count=2)
        self.assertContains(page, "same proposed time", count=2)
        self.assertContains(page, "1 undated draft")
        self.assertNotContains(page, "test-3")
        self.assertNotContains(self.client.get(url+"&model=3"), "test-1")
        self.assertContains(self.client.get("/drafts/calendar/?day=2026-03-09"), "test-3")
        self.assertEqual(Client().get(url).status_code, 302)
        self.assertEqual(self.client.post(url).status_code, 405)
        self.assertEqual(self.client.get("/drafts/calendar/?day=invalid").status_code, 404)
        with self.settings(PRODUCTION=True):
            self.assertEqual(self.client.get(url).status_code, 404)
        self.submit(self.ticket(), "pending")
        self.assertContains(self.client.get(url), "Media unavailable", count=2)
        self.assertFalse(SpendEntry.objects.exists())
