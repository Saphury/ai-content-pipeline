from unittest.mock import patch
from django.db import connection, transaction, IntegrityError
from django.db.migrations.executor import MigrationExecutor
from django.test import Client, TestCase, TransactionTestCase
from accounts.models import User
from profiles.models import ReferenceProfile
from media_assets.models import SpendEntry


class SavedAccountTests(TestCase):
    library = "/models/reference-profiles/"
    one = library + "?model=1"
    three = library + "?model=3"

    def setUp(self):
        self.client.force_login(User.objects.create_user("owner", is_owner=True))

    def save(self, **kwargs):
        return self.client.post(self.library, dict(action="save", **kwargs))

    @patch("media_assets.apify_probe.api")
    def test_creators_and_tags(self, api):
        for pk, url in [(1, self.one), (3, self.three)]:
            self.assertContains(self.client.get(f"/models/{pk}/"), url)
            self.assertRedirects(self.client.get(f"/models/{pk}/reference-profiles/"), url)
        response = self.save(instagram="https://instagram.com/Demo/?igsh=ignored", profiles=[1])
        self.assertEqual(response.status_code, 302)
        entry = ReferenceProfile.objects.get()
        self.assertEqual(entry.display_name, "demo")
        original = entry.created_at
        self.assertIsNotNone(original)
        self.assertEqual(entry.profiles.get().pk, 1)
        self.assertContains(self.client.get(self.one), "https://www.instagram.com/demo/")
        self.assertEqual(self.client.post("/models/1/reference-profiles/", {"remove": entry.pk}).status_code, 400)
        self.save(entry=entry.pk, name="Example", instagram="@Demo", tiktok="https://tiktok.com/@Video",
                  profiles=[1, 3])
        entry.refresh_from_db()
        self.assertEqual(entry.display_name, "Example")
        self.assertEqual(list(entry.profiles.values_list("pk", flat=True)), [1, 3])
        self.assertEqual(list(entry.links), [("Instagram", "demo", "https://www.instagram.com/demo/"),
                                            ("TikTok", "video", "https://www.tiktok.com/@video")])
        self.save(entry=entry.pk, tiktok="Changed", profiles=[3])
        entry.refresh_from_db()
        self.assertEqual(entry.display_name, "changed")
        self.assertEqual(entry.instagram, "")
        self.assertEqual(entry.profiles.get().pk, 3)
        self.assertContains(self.save(entry=entry.pk, name="No accounts"), "at least one")
        self.assertEqual(self.save(entry=entry.pk, tiktok="changed", profiles=[2]).status_code, 200)
        self.assertEqual(entry.profiles.get().pk, 3)
        self.save(entry=entry.pk, tiktok="changed")
        entry.refresh_from_db()
        self.assertEqual(entry.created_at, original)
        self.assertFalse(entry.profiles.exists())
        self.assertFalse(SpendEntry.objects.exists())
        api.assert_not_called()

    def test_conflicts_do_not_merge_or_overwrite(self):
        self.save(instagram="@DEMO", profiles=[1])
        self.save(tiktok="@DEMO")
        entry = ReferenceProfile.objects.get(tiktok="demo")
        self.assertEqual(entry.display_name, "demo")
        self.assertContains(self.save(instagram="https://instagram.com/Demo", profiles=[3]), "already belongs")
        self.assertContains(self.save(tiktok="demo", instagram="free"), "already belongs")
        self.assertContains(self.save(entry=entry.pk, instagram="demo", tiktok="new"), "already belongs")
        self.assertEqual(ReferenceProfile.objects.count(), 2)
        self.assertEqual(ReferenceProfile.objects.get(instagram="demo").profiles.get().pk, 1)
        entry.refresh_from_db()
        self.assertEqual(entry.tiktok, "demo")
        for fields in ({}, {"instagram": "DeMo"}, {"tiktok": "DEMO"}):
            with self.assertRaises(IntegrityError), transaction.atomic():
                ReferenceProfile.objects.create(**fields)

    def test_optional_tags_and_global_removal(self):
        self.save(instagram="first")
        entry = ReferenceProfile.objects.get()
        self.assertFalse(entry.profiles.exists())
        self.save(instagram="second", tiktok="another", profiles=[1, 3])
        other = ReferenceProfile.objects.get(tiktok="another")
        self.assertEqual(other.profiles.count(), 2)
        delete = dict(action="delete", entry=other.pk)
        self.assertEqual(self.client.post(self.library, delete).status_code, 400)
        self.assertRedirects(self.client.post(self.library, dict(delete, confirm="global")), self.library)
        self.assertEqual(ReferenceProfile.objects.get(), entry)

    @patch("media_assets.apify_probe.api")
    def test_local_pickers(self, api):
        self.save(instagram="insta", tiktok="tok", profiles=[1, 3])
        self.save(tiktok="only")
        discovery = self.client.get("/sources/discovery/")
        for handle in ("insta", "tok", "only"):
            self.assertContains(discovery, "@"+handle)
        self.assertContains(discovery, 'data-tags="1 3"', count=2)
        for suffix in ("", "?tab=current"):
            stories = self.client.get("/sources/stories/" + suffix)
            self.assertContains(stories, "@insta")
            self.assertNotContains(stories, "@tok")
            self.assertNotContains(stories, "@only")
        self.assertFalse(SpendEntry.objects.exists())
        api.assert_not_called()

    def test_access_and_url_validation(self):
        self.assertEqual(Client().get(self.one).status_code, 302)
        for account in ("https://instagram.com/demo/", "https://tiktok.com/@demo/video/123",
                        "https://tiktok.com.example.org/@demo", "bad..name"):
            self.assertContains(self.save(tiktok=account), "selected platform")
        self.assertFalse(ReferenceProfile.objects.exists())
        self.save(tiktok="@Demo")
        self.assertEqual(list(ReferenceProfile.objects.get().links)[0][2], "https://www.tiktok.com/@demo")


class AccountMigrationTests(TransactionTestCase):
    def migrate(self, name):
        target = [("profiles", name)]
        executor = MigrationExecutor(connection)
        executor.migrate(target)
        return executor.loader.project_state(target).apps

    def test_merge_and_rollback(self):
        previous = "0008_upload_profile"
        current = "0009_shared_accounts"
        apps = self.migrate(previous)
        self.addCleanup(self.migrate, "0010_creators")
        models = apps.get_model("profiles", "Profile")
        accounts = apps.get_model("profiles", "ReferenceProfile")
        for pk, username in [(1, "Demo"), (3, "demo")]:
            models.objects.get_or_create(pk=pk, defaults={"name": f"Example {pk}"})
            accounts.objects.create(profile_id=pk, username=username, platform="instagram")
        accounts.objects.create(profile_id=1, username="demo", platform="tiktok")
        shared = self.migrate(current).get_model("profiles", "ReferenceProfile")
        self.assertEqual(shared.objects.count(), 2)
        entry = shared.objects.get(platform="instagram", username="demo")
        self.assertEqual(list(entry.profiles.values_list("pk", flat=True)), [1, 3])
        self.migrate(previous)
        self.assertEqual(accounts.objects.count(), 3)

    def test_preserve_creators(self):
        old = "0009_shared_accounts"
        current = "0010_creators"
        apps = self.migrate(old)
        self.addCleanup(self.migrate, current)
        accounts = apps.get_model("profiles", "ReferenceProfile")
        models = apps.get_model("profiles", "Profile")
        for pk in (1, 3):
            models.objects.get_or_create(pk=pk, defaults={"name": f"Example {pk}"})
        ig = accounts.objects.create(platform="instagram", username="same")
        ig.profiles.add(1, 3)
        tt = accounts.objects.create(platform="tiktok", username="same")
        self.migrate(current)
        self.assertEqual(list(ReferenceProfile.objects.values_list("pk", "instagram", "tiktok", "created_at")),
                         [(tt.pk, "", "same", None), (ig.pk, "same", "", None)])
        self.assertEqual(list(ReferenceProfile.objects.get(pk=ig.pk).profiles.values_list("pk", flat=True)), [1, 3])
        self.assertFalse(ReferenceProfile.objects.get(pk=tt.pk).profiles.exists())
        self.migrate(old)
        self.assertEqual(accounts.objects.get(pk=tt.pk).username, "same")
