from pathlib import Path
from tempfile import TemporaryDirectory

from django.test import Client, TestCase

from accounts.models import User
from media_assets.models import Source, SourceUse, SpendEntry
from profiles.models import Profile, ReferenceVersion
from .test_media import image, picture


class Workspace(TestCase):
    def setUp(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(self.settings(PRIVATE_MEDIA_ROOT=root))
        self.owner = User.objects.create_user("owner", is_owner=True)
        self.client.force_login(self.owner)
        self.client.post("/sources/", dict(profile=1, route="generate", platform="manual", image=image()))
        self.source = Source.objects.get()
        self.path = f"/create/image/?model=1&source={self.source.pk}"

    def test_access(self):
        self.assertRedirects(Client().get(self.path), "/login/")
        csrf = Client(enforce_csrf_checks=True)
        csrf.force_login(self.owner)
        self.assertEqual(csrf.post(self.path, {"prompt": "test"}).status_code, 403)
        with self.settings(PRODUCTION=True):
            self.assertEqual(self.client.get(self.path).status_code, 404)
        self.client.force_login(User.objects.create_user("other"))
        self.assertEqual(self.client.get(self.path).status_code, 403)

    def test_draft(self):
        for index, pose in enumerate(["face", "face", "side"]):
            self.assertEqual(self.client.post("/models/1/references/", dict(
                pose=pose, previous=int(index == 1), image=image(picture(size=(30+index, 22))))).status_code, 302)
        page = self.client.get(self.path)
        self.assertContains(page, "Nano Banana Pro")
        self.assertContains(page, "checked", count=2)
        self.assertEqual([r.version for _, _, r in page.context["refs"]], [2, 1])
        self.assertIn("no-store", page.headers["Cache-Control"])
        stale = ReferenceVersion.objects.get(pose="face", version=1)
        data = dict(prompt="<script>test</script>", instructions="Sunlight")
        self.assertEqual(self.client.post(self.path, dict(data, references=[stale.pk])).status_code, 400)
        side = ReferenceVersion.objects.get(pose="side")
        page = self.client.post(self.path, dict(data, references=[side.pk]))
        self.assertEqual(page.context["chosen"], ["Side profile"])
        self.assertNotContains(page, data["prompt"])
        self.assertContains(page, "Sunlight")
        self.assertNotContains(self.client.get(self.path), "Sunlight")
        self.assertEqual(self.client.post(self.path, dict(prompt=" ")).status_code, 400)
        self.assertFalse(SourceUse.objects.exists())
        self.assertFalse(SpendEntry.objects.exists())

    def test_source_scope(self):
        other = User.objects.create_user("other")
        record = self.source.original
        record.owner = other
        record.save()
        self.assertEqual(self.client.get(self.path).status_code, 400)
        record.owner = self.owner
        record.duration_ms = 4000
        record.save()
        self.assertEqual(self.client.get(self.path).status_code, 400)
        video = self.path.replace("image", "video")
        self.assertContains(self.client.get(video), "Wan 3.0")
        self.assertContains(self.client.get(video), "<video")
        Profile.objects.filter(pk=1).update(active=False)
        self.assertEqual(self.client.get(video).status_code, 400)
        Profile.objects.filter(pk=1).update(active=True)
        Source.objects.update(route="review")
        self.assertEqual(self.client.get(video).status_code, 400)

    def test_shared_usage_and_cross_model_reuse(self):
        from uuid import uuid4
        self.client.post("/sources/", dict(profile=1, route="generate", platform="manual",
                                           image=image(picture(size=(85, 35)))))
        slide = Source.objects.exclude(pk=self.source.pk).get()
        slide.cover = self.source
        slide.position = 2
        slide.save()
        self.source.uses.create(profile_id=1, model_name=self.source.profile.name, actor=self.owner,
                                workflow_id=uuid4(), sequence=1, phase="generate")
        path = f"/create/video/?model=3&source={slide.pk}"
        page = self.client.post(path, {"prompt": "Move slowly"})
        self.assertContains(page, "Previously used")
        self.assertContains(page, "Carousel slide 2")
        self.assertContains(page, "Draft preview")
        self.assertEqual(SourceUse.objects.count(), 1)
        self.assertFalse(SpendEntry.objects.exists())
