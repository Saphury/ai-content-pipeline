"""Use independent PostgreSQL connections to exercise worker and owner races."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from unittest.mock import patch

from django.db import connections
from django.test import TransactionTestCase

from accounts.models import User
from media_assets.export_worker import run_next
from media_assets.image_export import process_image
from media_assets.models import DirectReview, MediaExport, SourceUse
from profiles.models import Profile
from .test_media import image


class WorkerConcurrency(TransactionTestCase):
    def test_reset_during_render_cancels_batch_and_other_worker_skips(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(self.settings(PRIVATE_MEDIA_ROOT=root))
        Profile.objects.get_or_create(pk=1, defaults={"name": "Synthetic review"})
        self.client.force_login(User.objects.create_user("owner", is_owner=True))
        self.client.post("/sources/", dict(profile=1, platform="manual", route="review", image=image()))
        token = self.client.get("/review/").context["direct"][0].ticket
        self.client.post("/review/", dict(direct=token, decision="approved"))
        url = f"/library/direct/{DirectReview.objects.get().pk}/"
        ticket = self.client.get(url).context["ticket"]
        self.client.post(url, dict(ticket=ticket, ratio="original", framing="fit"))
        started, resume = Event(), Event()

        def delayed(*args):
            started.set()
            self.assertTrue(resume.wait(10))
            return process_image(*args)

        def worker():
            try:
                return run_next()
            finally:
                connections.close_all()

        with patch("media_assets.export_worker.process_image", side_effect=delayed), ThreadPoolExecutor(2) as pool:
            first = pool.submit(worker)
            try:
                self.assertTrue(started.wait(5))
                self.assertIsNone(pool.submit(worker).result(timeout=3))
                token = self.client.get("/review/").context["direct"][0].ticket
                self.assertEqual(self.client.post("/review/", dict(direct=token, decision="pending")).status_code, 302)
            finally:
                resume.set()
            self.assertEqual(first.result(timeout=5).status, "canceled")
        batch = MediaExport.objects.get()
        self.assertFalse(batch.files)
        self.assertEqual(self.client.get(f"/exports/{batch.pk}/1/").status_code, 404)
        self.assertEqual(SourceUse.objects.count(), 1)
