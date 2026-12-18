from django.db import IntegrityError, transaction
from django.test import Client, TestCase
from accounts.models import User
from profiles.models import Profile, ProfileChange


class ProfileTests(TestCase):
    def setUp(self):
        self.owner = User.objects.create_user("owner", is_owner=True)
        self.client.force_login(self.owner)

    def test_seed_and_selection(self):
        self.assertContains(self.client.get("/"), "Manage models")
        self.assertEqual([(x.code, x.name, x.active) for x in Profile.objects.all()],
                         [("M01", "Bailey Hayes", True), ("M03", "Allison Bennett", True)])
        for pk in (1, 3):
            page = self.client.get(f"/models/{pk}/")
            self.assertEqual(page.context["selected"].pk, pk)
            self.assertIn("no-store", page["Cache-Control"])
        self.assertEqual(self.client.get("/models/2/").status_code, 404)
        self.assertEqual(self.client.get("/models/" + "9"*40 + "/").status_code, 404)

    def test_reserved_and_immutable(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Profile.objects.create(pk=2, name="Invalid")
        with self.assertRaises(IntegrityError), transaction.atomic():
            Profile.objects.filter(pk=1).update(id=10)

    def test_create_and_duplicate(self):
        data = {"name": " Demo ", "status": "active", "id": 2}
        response = self.client.post("/models/", data)
        item = Profile.objects.get(name="Demo")
        self.assertGreaterEqual(item.pk, 4)
        self.assertRedirects(response, f"/models/{item.pk}/")
        self.assertContains(self.client.post("/models/", dict(data, name="demo")), "already belongs")
        self.assertEqual(Profile.objects.count(), 3)
        self.assertEqual(item.changes.get().actor, self.owner)

    def test_status_history_and_separation(self):
        for status in ("inactive", "active"):
            self.client.post("/models/1/", {"id":3, "name":"Example", "status":status})
            self.assertEqual(Profile.objects.get(pk=1).active, status=="active")
        self.assertEqual(Profile.objects.get(pk=3).name, "Allison Bennett")
        self.assertEqual(ProfileChange.objects.filter(profile_id=1).count(), 2)
        self.assertFalse(Profile.objects.get(pk=3).changes.exists())

    def test_invalid_edit(self):
        for name in (" ", "allison bennett", "a"*101):
            self.assertEqual(self.client.post("/models/1/", {"name":name,"status":"active"}).status_code, 200)
        self.assertFalse(ProfileChange.objects.exists())

    def test_access(self):
        client = Client(enforce_csrf_checks=True)
        self.assertRedirects(client.get("/models/"), "/login/")
        client.force_login(self.owner)
        self.assertEqual(client.post("/models/1/").status_code, 403)
        client.force_login(User.objects.create_user("member"))
        self.assertEqual(client.get("/models/3/").status_code, 403)
        self.assertEqual(client.post("/models/").status_code, 403)
