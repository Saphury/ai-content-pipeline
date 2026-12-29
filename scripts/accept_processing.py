"""Isolated end-to-end direct import, review, private processing and export checks."""
import os
import select
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import LiveServerTestCase, override_settings

from accounts.models import User
from media_assets.models import MediaExport, SourceUse, SpendEntry
from media_assets.videos import sample_clip
from profiles.models import Profile
from tests.test_media import image, picture


@override_settings(STATIC_URL="/unused-static/", MEDIA_URL="/unused-media/",
                   KIE_GENERATION_ENABLED=False, KIE_ANALYSIS_ENABLED=False)
class ProcessingAcceptance(LiveServerTestCase):
    host = "127.0.0.1"

    def browser(self, stage):
        command = [os.environ["PLAYWRIGHT_PYTHON"], str(Path(__file__).with_name("processing_browser.py")),
                   self.live_server_url, stage]
        cookie = self.client.cookies[settings.SESSION_COOKIE_NAME].value.encode()
        if stage != "queue":
            subprocess.run(command, input=cookie, check=True, timeout=90)
            return
        with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE) as child:
            try:
                child.stdin.write(cookie)
                child.stdin.close()
                self.assertTrue(select.select([child.stdout], [], [], 45)[0])
                self.assertEqual(child.stdout.readline().strip(), b"queued")
                self.assertEqual(MediaExport.objects.get().status, "queued")
                for _ in range(2):
                    call_command("export_worker", once=True)
                self.assertEqual(child.wait(timeout=45), 0)
            finally:
                if child.poll() is None:
                    child.kill()

    def test_complete_collection(self):
        self.assertFalse(settings.PRODUCTION)
        root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(self.settings(PRIVATE_MEDIA_ROOT=root))
        Profile.objects.get_or_create(pk=1, defaults={"name": "Synthetic processing"})
        self.client.force_login(User.objects.create_user("owner", is_owner=True))
        response = self.client.post("/sources/", dict(profile=1, platform="manual", route="review",
            mode="carousel", image=[image(picture(size=(480, 640))),
            SimpleUploadedFile("test.mp4", sample_clip(), "video/mp4")]))
        self.assertEqual(response.status_code, 302)
        self.assertFalse(SourceUse.objects.exists())
        self.browser("queue")
        batch = MediaExport.objects.get()
        self.assertEqual(batch.status, "ready", batch.reason)
        self.assertEqual([row["mime"] for row in batch.files], ["video/mp4", "image/jpeg"])
        self.assertEqual(len({row["key"] for row in batch.files}), 2)
        from publishing.models import Caption, Draft
        self.client.post("/drafts/captions/", dict(title="Sample", body="collection", profile=1))
        self.browser("download")
        caption = Caption.objects.get()
        self.client.post(f"/drafts/captions/{caption.pk}/", dict(title="Edited", body="new", version=1))
        caption.refresh_from_db()
        self.assertEqual(caption.body, "new")
        self.assertEqual(Draft.objects.get().caption, "Synthetic collection edited")
        self.assertEqual(SourceUse.objects.count(), 1)
        self.assertFalse(SpendEntry.objects.exists())
        self.assertEqual(self.client.get(f"/exports/{batch.pk}/1/").status_code, 404)
