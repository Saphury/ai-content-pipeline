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

    @patch("media_assets.apify_probe.api")
    def test_shared_tags_and_filters(self, api):
        for pk, url in [(1, self.one), (3, self.three)]:
            self.assertContains(self.client.get(f"/models/{pk}/"), url)
            self.assertRedirects(self.client.get(f"/models/{pk}/reference-profiles/"), url)
        args = dict(platform="instagram", account="https://instagram.com/Demo/?igsh=ignored", profiles=[1])
        self.assertEqual(self.client.post(self.one, args).status_code, 302)
        entry = ReferenceProfile.objects.get()
        self.assertContains(self.client.get(self.one), "https://www.instagram.com/demo/")
        self.assertNotContains(self.client.get(self.three), "@demo")
        response = self.client.post(self.three, dict(args, account="@DEMO", profiles=[3]), follow=True)
        self.assertContains(response, "Already saved")
        self.assertEqual(ReferenceProfile.objects.count(), 1)
        self.assertEqual(list(entry.profiles.values_list("pk", flat=True)), [1, 3])
        with self.assertRaises(IntegrityError), transaction.atomic():
            ReferenceProfile.objects.create(platform="instagram", username="demo")
        self.assertEqual(self.client.post("/models/1/reference-profiles/", {"remove": entry.pk}).status_code, 400)
        update = dict(action="assign", entry=entry.pk)
        self.assertRedirects(self.client.post(self.one, dict(update, profiles=[3])), self.one)
        self.assertEqual(entry.profiles.get().pk, 3)
        self.assertNotContains(self.client.get(self.one), "@demo")
        self.assertEqual(self.client.post(self.three, dict(update, profiles=[2])).status_code, 400)
        self.assertRedirects(self.client.post(self.three, update), self.three)
        self.assertContains(self.client.get(self.library+"?model=unassigned"), "@demo")
        self.assertFalse(entry.profiles.exists())
        self.assertFalse(SpendEntry.objects.exists())
        api.assert_not_called()

    def test_optional_tags_and_global_removal(self):
        self.client.post(self.library, dict(platform="instagram", account="@demo"))
        entry = ReferenceProfile.objects.get()
        self.assertFalse(entry.profiles.exists())
        self.client.post(self.library, dict(platform="tiktok", account="@demo", profiles=[1, 3]))
        other = ReferenceProfile.objects.get(platform="tiktok")
        self.assertEqual(other.profiles.count(), 2)
        delete = dict(action="delete", entry=other.pk)
        self.assertEqual(self.client.post(self.library, delete).status_code, 400)
        self.assertEqual(self.client.post(self.one, dict(delete, entry=entry.pk, confirm="global")).status_code, 404)
        self.assertRedirects(self.client.post(self.one, dict(delete, confirm="global")), self.one)
        self.assertEqual(ReferenceProfile.objects.get(), entry)

    @patch("media_assets.apify_probe.api")
    def test_local_pickers(self, api):
        self.client.post(self.library, dict(platform="instagram", account="insta"))
        self.client.post(self.library, dict(platform="tiktok", account="tok", profiles=[1]))
        discovery = self.client.get("/sources/discovery/")
        self.assertContains(discovery, "@tok")
        self.assertContains(discovery, "@insta")
        for suffix in ("", "?tab=current"):
            stories = self.client.get("/sources/stories/" + suffix)
            self.assertContains(stories, "@insta")
            self.assertNotContains(stories, "@tok")
        self.assertFalse(SpendEntry.objects.exists())
        api.assert_not_called()

    def test_access_and_url_validation(self):
        self.assertEqual(Client().get(self.one).status_code, 302)
        for account in ("https://instagram.com/demo/", "https://tiktok.com/@demo/video/123",
                        "https://tiktok.com.example.org/@demo", "bad..name"):
            self.assertContains(self.client.post(self.one, dict(platform="tiktok", account=account)), "selected platform")
        self.assertFalse(ReferenceProfile.objects.exists())
        self.client.post(self.one, dict(platform="tiktok", account="@Demo"))
        self.assertEqual(ReferenceProfile.objects.get().url, "https://www.tiktok.com/@demo")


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
        self.addCleanup(self.migrate, current)
        models = apps.get_model("profiles", "Profile")
        accounts = apps.get_model("profiles", "ReferenceProfile")
        for pk, username in [(1, "Demo"), (3, "demo")]:
            models.objects.get_or_create(pk=pk, defaults={"name": f"Example {pk}"})
            accounts.objects.create(profile_id=pk, username=username, platform="instagram")
        accounts.objects.create(profile_id=1, username="demo", platform="tiktok")
        self.migrate(current)
        self.assertEqual(ReferenceProfile.objects.count(), 2)
        entry = ReferenceProfile.objects.get(platform="instagram", username="demo")
        self.assertEqual(list(entry.profiles.values_list("pk", flat=True)), [1, 3])
        self.migrate(previous)
        self.assertEqual(accounts.objects.count(), 3)
