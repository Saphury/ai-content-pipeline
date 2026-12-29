"""Optional Chromium acceptance test. Run through Django's test runner only."""
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.conf import settings
from django.core.management import call_command
from django.test import LiveServerTestCase, override_settings

from accounts.models import User
from profiles.models import Profile
from media_assets.models import (
    CandidateReview, GenerationJob, GenerationOutput, Source, SourceUse, SpendEntry,
)
from media_assets.videos import sample_clip
from tests.test_media import image, picture


@override_settings(
    STATIC_URL="/unused-static/", MEDIA_URL="/unused-media/",
    KIE_GENERATION_ENABLED=True, KIE_ANALYSIS_ENABLED=False,
    DAILY_SPEND_USD="1", MONTHLY_SPEND_USD="2", KIE_DAILY_USD="1", KIE_MONTHLY_USD="1",
)
class GenerationAcceptance(LiveServerTestCase):
    host = "127.0.0.1"

    def browser(self, stage):
        subprocess.run(
            [os.environ["PLAYWRIGHT_PYTHON"], str(Path(__file__).with_name("generation_browser.py")),
             self.live_server_url, str(self.source.pk), stage],
            input=self.client.cookies[settings.SESSION_COOKIE_NAME].value.encode(),
            check=True, timeout=90,
        )

    def test_compose_generate_and_review(self):
        self.exercise(False)

    def test_soft_launch_simulated_r2(self):
        self.exercise(True)

    def exercise(self, production):
        self.assertFalse(settings.PRODUCTION)
        root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(self.settings(PRIVATE_MEDIA_ROOT=root))
        if production:
            from tests.r2_fixture import simulate_bucket
            simulate_bucket(self)
            self.enterContext(self.settings(PRODUCTION=True, SOFT_LAUNCH=True, PRIVATE_R2=()))
        Profile.objects.get_or_create(pk=1, defaults={"name": "Synthetic review"})
        self.client.force_login(User.objects.create_user("owner", is_owner=True))
        self.client.post("/sources/", dict(profile=1, route="generate", platform="manual",
                                           image=image(picture(size=(480, 640)))))
        self.client.post("/models/1/references/", dict(pose="face", previous=0,
                                                       image=image(picture(size=(300, 300)))))
        self.source = Source.objects.get()
        with patch("media_assets.dispatch.api") as api, patch("media_assets.dispatch.download") as download:
            self.browser("submit")
            self.assertEqual(GenerationJob.objects.count(), 2)
            self.assertEqual(SpendEntry.objects.count(), 3)
            self.assertFalse(SourceUse.objects.exists())
            api.assert_not_called()
            for job in GenerationJob.objects.all():
                video = job.snapshot["engine"] == "Wan 3.0"
                mode = "video" if video else "image"
                self.assertEqual(job.snapshot["inputs"]["prompt"], "Updated review " + mode)
                model = "wan/3-0-video" if video else "nano-banana-pro"
                tasks = [f"{mode}{i}" for i in range(1 if video else 2)]
                api.side_effect = (
                    [{"downloadUrl": "https://tempfile.redpandaai.co/master.png"}]
                    + [dict(taskId=task) for task in tasks]
                    + [dict(taskId=task, model=model, state="success", creditsConsumed=16 if video else 18,
                            resultJson='{"resultUrls":["https://tempfile.aiquickdraw.com/item"]}')
                       for task in tasks]
                )
                download.return_value = sample_clip() if video else picture()
                for _ in range(3):
                    call_command("generation_worker", once=True, job=str(job.pk))
                job.refresh_from_db()
                self.assertEqual(job.status, "complete")
            self.assertEqual(GenerationOutput.objects.count(), 3)
            self.assertEqual(SourceUse.objects.count(), 2)
            self.browser("review")
            self.assertEqual(CandidateReview.objects.count(), 4)
            self.assertEqual(SpendEntry.objects.count(), 3)
            self.assertEqual(SourceUse.objects.count(), 2)
            from media_assets.models import MediaExport
            from media_assets.export_worker import run_next
            api.reset_mock()
            for event in CandidateReview.objects.filter(decision="approved"):
                url = f"/library/candidate/{event.pk}/"
                ticket = self.client.get(url).context["ticket"]
                response = self.client.post(url, dict(ticket=ticket, ratio="original", framing="fit"))
                self.assertEqual(response.status_code, 302)
                batch = run_next()
                self.assertEqual(batch.status, "ready", batch.reason)
                if production:
                    self.assertEqual(self.client.get(f"/drafts/new/{batch.pk}/").status_code, 404)
                else:
                    from publishing.models import Draft
                    draft_url = f"/drafts/new/{batch.pk}/"
                    ticket = self.client.get(draft_url).context["ticket"]
                    kind = "reel" if batch.files[0]["mime"] == "video/mp4" else "photo"
                    response = self.client.post(draft_url, dict(ticket=ticket, kind=kind, disclosure="no"))
                    self.assertEqual(response.status_code, 302)
                    self.assertTrue(Draft.objects.get(batch=batch).disclosure)
                path = f"/exports/{batch.pk}/1/"
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)
                if batch.files[0]["mime"] == "video/mp4":
                    preview = self.client.get(path+"?preview=1", HTTP_RANGE="bytes=0-19")
                    self.assertEqual(preview.status_code, 206)
                    self.assertEqual(preview.content, response.content[:20])
            self.assertEqual(MediaExport.objects.count(), 2)
            self.assertEqual({b.files[0]["mime"] for b in MediaExport.objects.all()}, {"image/jpeg", "video/mp4"})
            self.assertEqual(SourceUse.objects.count(), 2)
            self.assertEqual(SpendEntry.objects.count(), 3)
            api.assert_not_called()
