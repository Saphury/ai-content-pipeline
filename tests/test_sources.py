from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.core.exceptions import PermissionDenied
from django.test import Client, TestCase

from accounts.models import User
from media_assets.models import Source
from media_assets.storage import StorageError
from media_assets.uploads import provider_read_url
from profiles.models import Profile
from .test_media import image, picture


class SourceTests(TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(self.settings(PRIVATE_MEDIA_ROOT=self.root))
        self.owner = User.objects.create_user("owner", is_owner=True)
        self.client.force_login(self.owner)

    def send(self, **changes):
        data = dict(profile=1, route="review", platform="manual",
                    image=image())
        return self.client.post("/sources/", {**data, **changes})

    def test_import(self):
        self.assertRedirects(self.send(), "/sources/")
        item = Source.objects.get()
        self.assertEqual(item.profile_id, 1)
        self.assertTrue(item.original.events.filter(actor=self.owner, action="uploaded").exists())
        self.assertNotContains(self.client.get("/sources/"), "Credit")
        self.assertEqual(self.send(profile=3).status_code, 400)
        self.assertEqual(Source.objects.count(), 1)
        path = f"/sources/{item.original_id}/download/"
        self.assertEqual(b"".join(self.client.get(path).streaming_content), image().read())
        self.assertRedirects(Client().get(path), "/login/")
        self.assertEqual(self.client.get(path.replace("sources", "media")).status_code, 404)
        with self.assertRaises(PermissionDenied):
            provider_read_url(self.owner, item.original_id)

    def test_invalid(self):
        for changes in [dict(route="publish"),
                        dict(url="https://example.org/?key=demo"), dict(image=image(b"bad")),
                        dict(image=[image(), image()])]:
            self.assertEqual(self.send(**changes).status_code, 400)
        Profile.objects.filter(pk=1).update(active=False)
        self.assertEqual(self.send().status_code, 400)
        self.assertFalse(Source.objects.exists())

    def test_protection(self):
        csrf = Client(enforce_csrf_checks=True)
        csrf.force_login(self.owner)
        self.assertEqual(csrf.post("/sources/").status_code, 403)
        self.client.force_login(User.objects.create_user("other"))
        self.assertEqual(self.client.get("/sources/").status_code, 403)
        self.assertEqual(self.send().status_code, 403)

    def test_failure(self):
        with patch("media_assets.storage.LocalStore.put", side_effect=StorageError):
            self.assertEqual(self.send().status_code, 503)
        self.assertFalse(Source.objects.exists())
        self.assertEqual(self.send(route="generate").status_code, 302)

    def test_video(self):
        data = self.client.get("/sources/sample/").content
        clip = lambda: image(data, "clip.mp4", "video/mp4")
        self.assertEqual(self.send(image=clip()).status_code, 302)
        item = Source.objects.get()
        self.assertEqual(item.original.duration_ms, 4000)
        self.assertEqual(self.send(image=clip()).status_code, 400)
        path = f"/sources/{item.original_id}/preview/"
        self.assertRedirects(Client().get(path), "/login/")
        self.assertEqual(self.client.get(path.replace("sources", "media")).status_code, 404)
        response = self.client.get(path, HTTP_RANGE="bytes=5-20")
        self.assertEqual(response.status_code, 206)
        self.assertIn("no-store", response["Cache-Control"])
        self.assertEqual(response.content, data[5:21])
        self.assertEqual(self.client.get(path, HTTP_RANGE="bytes=-4").content, data[-4:])
        self.assertEqual(self.client.get(path, HTTP_RANGE="bytes=99999999-").status_code, 416)
        original = self.client.get(path.replace("preview", "download"))
        self.assertEqual(b"".join(original.streaming_content), data)
        self.assertTrue(item.original.events.filter(action="downloaded").exists())
        with self.settings(PRODUCTION=True):
            self.assertEqual(self.client.get("/sources/sample/").status_code, 404)

    def test_video_validation(self):
        data = self.client.get("/sources/sample/").content
        for raw, mime in [(data, "image/png"), (data[:200], "video/mp4"), (b"bad", "video/mp4")]:
            self.assertEqual(self.send(image=image(raw, "clip.mp4", mime)).status_code, 400)
        self.assertEqual(self.client.post("/models/1/references/", dict(
            pose="face", previous=0, image=image(data, "clip.mp4", "video/mp4"))).status_code, 400)
        self.assertFalse(Source.objects.exists())

    def test_carousel(self):
        clip = self.client.get("/sources/sample/").content
        files = [image(clip, "first.mp4", "video/mp4"), image(name="second.png")]
        self.assertEqual(self.send(image=files, mode="carousel").status_code, 302)
        cover = Source.objects.get(cover=None)
        self.assertEqual(cover.original.filename, "first.mp4")
        slide = cover.slides.get(position=2)
        self.assertEqual(slide.original.filename, "second.png")
        self.assertEqual(slide.profile_id, cover.profile_id)
        self.assertContains(self.client.get("/sources/"), "Carousel · 2 slides")

    def test_separate_and_duplicate(self):
        def pair():
            return [image(), image(picture(size=(12, 15)))]
        self.assertEqual(self.send(mode="carousel").status_code, 400)
        self.assertEqual(self.send(image=pair(), mode="separate").status_code, 302)
        self.assertEqual(Source.objects.filter(cover=None).count(), 2)
        self.assertEqual(self.send(image=[image(picture(size=(51, 10))), image()], mode="carousel").status_code, 400)
        self.assertEqual(Source.objects.count(), 2)
        self.assertEqual(self.send(image=image(picture(size=(51, 10)))).status_code, 302)

    def test_mid_batch_failure(self):
        from media_assets.storage import LocalStore
        put = LocalStore.put
        calls = []
        def fail_second(store, key, data, mime):
            calls.append(key)
            if len(calls) == 2:
                raise StorageError
            put(store, key, data, mime)

        with patch.object(LocalStore, "put", fail_second):
            response = self.send(image=[image(), image(picture(size=(15, 10)))], mode="carousel")
        self.assertEqual(response.status_code, 503)
        self.assertFalse(Source.objects.exists())
        self.assertEqual(len(calls), 2)
        self.assertFalse((Path(self.root) / calls[0]).exists())

    def test_import_without_legal_declarations(self):
        self.assertEqual(self.send().status_code, 302)
        page = self.client.get("/sources/")
        for label in ('name="rights"', 'name="authorized"', 'permission', 'I own this work'):
            self.assertNotContains(page, label)
        self.assertNotContains(page, "attribution")

    def test_credit_retired(self):
        self.assertEqual(self.send(attribution="Ignored", url="https://example.org/photo").status_code, 302)
        source = Source.objects.get()
        self.assertEqual(source.attribution, "")
        Source.objects.update(attribution="Historical credit")
        page = self.client.get("/sources/")
        self.assertNotContains(page, "Historical credit")
        self.assertContains(page, "https://example.org/photo")

    def test_usage_history(self):
        self.send()
        source = Source.objects.get()
        url = f"/sources/{source.pk}/usage/"
        self.assertContains(self.client.get(url), "Unused")
        self.client.get(f"/sources/{source.original_id}/preview/")
        self.assertFalse(source.uses.exists())
        data = dict(profile=1, phase="review", previous=0)
        self.assertEqual(self.client.post(url, data).status_code, 302)
        self.assertEqual(self.client.post(url, data).status_code, 409)
        self.assertContains(self.client.get("/sources/"), "Previously used")
        Profile.objects.filter(pk=1).update(name="Changed")
        self.assertContains(self.client.get(url), "Bailey Hayes")
        data.update(profile=3, phase="generate", previous=1)
        self.assertEqual(self.client.post(url, data).status_code, 400)
        data.update(confirm="on")
        self.assertEqual(self.client.post(url, data).status_code, 302)
        self.assertEqual(self.client.post(url, data).status_code, 409)
        self.assertEqual(list(source.uses.values_list("profile_id", "acknowledged")), [(3, True), (1, False)])
        self.assertEqual(source.uses.first().actor, self.owner)
        self.assertEqual(Source.objects.get().profile_id, 1)

    def test_usage_protection(self):
        self.send()
        source = Source.objects.get()
        url = f"/sources/{source.pk}/usage/"
        data = dict(profile=1, phase="review", previous=0)
        self.assertRedirects(Client().get(url), "/login/")
        csrf = Client(enforce_csrf_checks=True)
        csrf.force_login(self.owner)
        self.assertEqual(csrf.post(url, data).status_code, 403)
        Profile.objects.filter(pk=1).update(active=False)
        self.assertEqual(self.client.post(url, data).status_code, 400)
        User.objects.filter(pk=self.owner.pk).update(is_owner=False)
        self.client.force_login(User.objects.create_user("second", is_owner=True))
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.post(url, data).status_code, 404)
        self.assertFalse(source.uses.exists())

    def test_shared_carousel_history(self):
        self.send(image=[image(), image(picture(size=(18, 28)))], mode="carousel")
        cover = Source.objects.get(cover=None)
        data = dict(profile=1, phase="review", previous=0)
        self.assertEqual(self.client.post(f"/sources/{cover.slides.get().pk}/usage/", data).status_code, 404)
        url = f"/sources/{cover.pk}/usage/"
        self.assertContains(self.client.get(url), "all 2 carousel slides")
        self.assertEqual(self.client.post(url, data).status_code, 302)
        self.assertContains(self.client.get("/sources/"), "Previously used", count=1)
