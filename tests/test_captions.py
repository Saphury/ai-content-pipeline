from django.test import TestCase, Client
from accounts.models import User
from publishing.models import Caption


class CaptionTests(TestCase):
    url = "/drafts/captions/"

    def setUp(self):
        self.owner = User.objects.create_user("owner", is_owner=True)
        self.client.force_login(self.owner)

    def test_scoped_unique_names_and_stale_edits(self):
        params = dict(title="Summer", body="Original")
        for scope in ("", "1", "3"):
            self.assertRedirects(self.client.post(self.url, params | {"profile": scope}), self.url)
            self.assertContains(self.client.post(self.url, dict(title="summer", body="two", profile=scope)),
                                "different title")
        self.assertEqual(Caption.objects.count(), 3)
        row = Caption.objects.get(profile_id=1)
        path = f"{self.url}{row.pk}/"
        self.assertRedirects(self.client.post(path, dict(title="Edit", body="new", profile=3, version=1)), self.url)
        row.refresh_from_db()
        self.assertEqual(row.profile_id, 1)
        self.assertEqual(row.version, 2)
        self.assertEqual(self.client.post(path, dict(action="archive", version=1)).status_code, 409)
        self.assertRedirects(self.client.post(path, dict(action="archive", version=2)), self.url)
        self.assertEqual(self.client.get(path).status_code, 404)
        self.assertTrue(Caption.objects.get(pk=row.pk).archived)

    def test_access(self):
        self.assertEqual(Client().get(self.url).status_code, 302)
        with self.settings(PRODUCTION=True):
            self.assertEqual(self.client.get(self.url).status_code, 404)
        self.client.post(self.url, dict(title="X", body=" "))
        self.client.post(self.url, dict(title="X", body="x"*2201))
        self.assertFalse(Caption.objects.exists())
