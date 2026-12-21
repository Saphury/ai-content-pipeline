from pathlib import Path
from hashlib import sha256
from media_assets.storage import private_store
from tempfile import TemporaryDirectory
from uuid import uuid4, uuid5

from django.test import Client, TestCase

from accounts.models import User
from media_assets.models import CandidateReview, GenerationJob, GenerationOutput, Source, SourceUse, SpendEntry
from .test_media import image, picture


class CandidateHistory(TestCase):
    url = "/create/history/"

    def setUp(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(self.settings(PRIVATE_MEDIA_ROOT=root))
        self.owner = User.objects.create_user("owner", is_owner=True)
        self.client.force_login(self.owner)
        self.client.post("/sources/", dict(profile=1, route="generate", platform="manual", image=image()))
        source = Source.objects.get()
        self.job = GenerationJob.objects.create(source=source, profile_id=1, dry_run=False,
            status="complete", fingerprint="a"*64, snapshot=dict(engine="Nano Banana Pro",
            inputs=dict(candidates=2, prompt="<script>secret</script>", source_role="guide")))
        self.rows = []
        data = picture()
        for i in range(2):
            entry = SpendEntry.objects.create(job=uuid5(self.job.pk, str(i)), provider="Kie.ai",
                estimate=".09", reserved=".09", result="succeeded", endpoint="createTask")
            self.rows.append(GenerationOutput.objects.create(spend=entry, owner=self.owner,
                generation=self.job, sha256=sha256(data).hexdigest(), content_type="image/png", width=32,
                height=24, byte_size=len(data), prompt="example"))
            private_store().put("media/" + entry.pk.hex, data, "image/png")
        self.data = dict(output=self.rows[0].pk, decision="approved", revision="0")

    def test_reporting_access_and_local_totals(self):
        from datetime import timedelta
        from django.utils import timezone

        url = "/activity/"
        self.assertEqual(Client().get(url).status_code, 302)
        with self.settings(PRODUCTION=True, SOFT_LAUNCH=False):
            self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.get(url + "?period=bad").status_code, 404)
        self.assertEqual(self.client.post(url).status_code, 405)
        self.client.post(self.url, self.data)
        decision = CandidateReview.objects.get()
        self.client.post(self.url, dict(self.data, revision=decision.pk, decision="rejected"))
        SpendEntry.objects.filter(pk=self.rows[0].pk).update(actual=".08", reconciled_at=timezone.now())
        SpendEntry.objects.filter(pk=self.rows[1].pk).update(created_at=timezone.now()-timedelta(days=40))
        response = self.client.get(url)
        self.assertIn("no-store", response["Cache-Control"])
        self.assertContains(response, "2 delivered · 1 pending · 0 approved · 1 rejected")
        self.assertContains(response, "0.080000 confirmed · 0.000000 reserved")
        self.assertContains(response, "all dates total 0.090000")
        self.assertNotContains(response, "secret")
        self.assertContains(self.client.get(url + "?period=all"), "0.090000 reserved")
        self.client.force_login(User.objects.create_user("viewer"))
        self.assertEqual(self.client.get(url).status_code, 403)

    def test_independent_decisions_replay_and_stale_form(self):
        for _ in range(2):
            self.assertEqual(self.client.post(self.url, self.data).status_code, 302)
        event = CandidateReview.objects.get()
        self.assertEqual(event.actor, self.owner)
        self.assertEqual(self.client.post(self.url, dict(self.data, decision="rejected")).status_code, 409)
        self.client.post(self.url, dict(self.data, output=self.rows[1].pk, decision="rejected"))
        for status, number in (("approved", 1), ("rejected", 2)):
            page = self.client.get(self.url, dict(status=status, model=1, job=str(self.job.pk)))
            self.assertContains(page, f"Candidate {number} · {status.title()}")
            self.assertNotContains(page, f"Candidate {3-number} ·")
        self.client.post(self.url, dict(self.data, decision="pending", revision=event.pk))
        page = self.client.get(self.url, dict(status="pending"))
        self.assertContains(page, "Candidate 1 · Pending")
        self.assertContains(page, "Approved ·")
        self.assertEqual(CandidateReview.objects.count(), 3)
        self.job.refresh_from_db()
        self.assertEqual(self.job.status, "complete")
        self.assertEqual(SpendEntry.objects.count(), 2)
        self.assertFalse(SourceUse.objects.exists())

    def test_access_and_invalid_inputs(self):
        self.assertEqual(Client().get(self.url).status_code, 302)
        csrf = Client(enforce_csrf_checks=True)
        csrf.force_login(self.owner)
        self.assertEqual(csrf.post(self.url, self.data).status_code, 403)
        self.assertEqual(self.client.post(self.url, dict(self.data, decision="publish")).status_code, 400)
        self.assertEqual(self.client.post(self.url, dict(self.data, output=uuid4())).status_code, 404)
        with self.settings(PRODUCTION=True):
            self.assertEqual(self.client.get(self.url).status_code, 404)
        other = User.objects.create_user("staff", is_staff=True)
        self.client.force_login(other)
        self.assertEqual(self.client.post(self.url, self.data).status_code, 403)
        self.client.force_login(self.owner)
        for changes in (dict(owner=other), dict(owner=self.owner, generation=None)):
            GenerationOutput.objects.filter(pk=self.rows[0].pk).update(**changes)
            self.assertEqual(self.client.post(self.url, self.data).status_code, 404)
        self.assertFalse(CandidateReview.objects.exists())

    def test_history_includes_failures_and_excludes_dry_runs(self):
        page = self.client.get(self.url)
        self.assertContains(page, "&lt;script&gt;secret&lt;/script&gt;")
        self.assertIn("no-store", page["Cache-Control"])
        self.assertContains(self.client.get(self.url, dict(job="bogus")), "No matching jobs")
        GenerationJob.objects.update(dry_run=True)
        self.assertContains(self.client.get(self.url), "No matching jobs")
        self.assertEqual(self.client.post(self.url, self.data).status_code, 404)
        GenerationJob.objects.update(dry_run=False, status="failed", reason="Provider failed")
        SpendEntry.objects.update(result="failed")
        page = self.client.get(self.url)
        self.assertContains(page, "Provider failed")
        self.assertNotContains(page, "Candidate 1")
        self.assertEqual(self.client.post(self.url, self.data).status_code, 404)

    def test_generated_export_is_bound_to_decision(self):
        from media_assets.models import MediaExport
        self.client.post(self.url, self.data)
        decision = CandidateReview.objects.get()
        url = f"/library/candidate/{decision.pk}/"
        self.assertContains(self.client.get("/library/"), url)
        page = self.client.get(url)
        self.assertEqual(page.status_code, 200)
        params = dict(ticket=page.context["ticket"], ratio="original", framing="fit")
        self.assertEqual(self.client.post(url, params).status_code, 302)
        self.assertEqual(MediaExport.objects.get().candidate, decision)
        self.client.post(self.url, dict(self.data, revision=decision.pk, decision="rejected"))
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(Client().get(url).status_code, 302)

    def test_unavailable_candidate_cannot_be_approved(self):
        key = "media/" + self.rows[0].pk.hex
        store = private_store()
        store.remove(key)
        self.assertEqual(self.client.post(self.url, self.data).status_code, 503)
        store.put(key, b"damaged", "image/png")
        self.assertEqual(self.client.post(self.url, self.data).status_code, 503)
        self.assertFalse(CandidateReview.objects.exists())
        self.assertEqual(self.client.post(self.url, dict(self.data, decision="rejected")).status_code, 302)

    def test_compare_versions(self):
        url = f"/create/variants/{self.job.source_id}/"
        self.assertContains(self.client.get(self.url), url)
        self.assertEqual(Client().get(url).status_code, 302)
        self.assertEqual(self.client.get("/create/variants/999999/").status_code, 404)
        self.assertEqual(self.client.post(url).status_code, 405)
        with self.settings(PRODUCTION=True, SOFT_LAUNCH=False):
            self.assertEqual(self.client.get(url).status_code, 404)
        self.assertContains(self.client.get(url + "?approved=1"), "No approved versions")
        self.client.post(self.url, self.data)
        page = self.client.get(url)
        self.assertIn("no-store", page["Cache-Control"])
        self.assertContains(page, "Final prompt", count=2)
        self.assertContains(self.client.get(url + "?approved=1"), "Final prompt", count=1)
        self.assertEqual(SpendEntry.objects.count(), 2)
        self.assertFalse(SourceUse.objects.exists())

    def test_carousel_navigation_is_read_only(self):
        self.client.post("/sources/", dict(profile=1, route="generate", platform="manual",
            image=image(picture(size=(50, 48)))))
        source = self.job.source
        slide = Source.objects.exclude(pk=source.pk).get()
        slide.cover, slide.position = source, 2
        slide.save()
        source.collection_size = 2
        source.save()
        url = f"/create/image/?model=1&source={slide.pk}"
        page = self.client.get(url)
        self.assertContains(page, "2 saved for this model")
        self.assertContains(page, f"/create/image/?model=1&amp;source={source.pk}")
        self.assertContains(page, "Current slide")
        self.assertNotContains(self.client.get(url.replace("model=1", "model=3")), "2 saved")
        source.route = "review"
        source.save()
        self.assertContains(self.client.get(url), "Incomplete carousel")
        self.assertFalse(SourceUse.objects.exists())
        self.assertEqual(SpendEntry.objects.count(), 2)

    def test_variant_requires_matching_origin_and_never_submits(self):
        job = self.job
        job.snapshot.update(sha256=job.source.original.sha256,
                            references=[dict(id=999, version=1, sha256="a"*64)])
        job.snapshot["inputs"].update(resolution="4K", aspect_ratio="9:16", output_format="PNG")
        job.save()
        url = f"/create/image/?model=1&source={job.source_id}&variant={self.rows[0].pk}"
        page = self.client.get(url)
        self.assertContains(page, "Some original master references changed")
        self.assertEqual(page.context["selected"], [])
        self.assertEqual(page.context["form"]["candidates"].value(), 1)
        self.assertEqual(page.context["form"]["resolution"].value(), "4K")
        self.assertEqual(page.context["form"]["prompt"].value(), "example")
        self.assertNotIn("live_ticket", page.context)
        self.assertEqual(self.client.get(url.replace("model=1", "model=3")).status_code, 404)
        self.assertEqual(self.client.get(url.replace("/image/", "/video/")).status_code, 404)
        self.assertEqual(self.client.get(url+"invalid").status_code, 404)
        self.assertEqual(GenerationJob.objects.count(), 1)
        self.assertEqual(SpendEntry.objects.count(), 2)
        self.assertFalse(SourceUse.objects.exists())

    def test_variant_ticket_and_duplicate_protection(self):
        self.job.snapshot.update(sha256=self.job.source.original.sha256, references=[])
        self.job.save()
        url = f"/create/image/?model=1&source={self.job.source_id}"
        first, second = [url+f"&variant={row.pk}" for row in self.rows]
        params = dict(candidates=1, aspect_ratio="9:16", resolution="1K", source_role="reference",
                      output_format="PNG", prompt="New setting")
        with self.settings(KIE_GENERATION_ENABLED=True, DAILY_SPEND_USD="5", MONTHLY_SPEND_USD="5",
                           KIE_DAILY_USD="5", KIE_MONTHLY_USD="5"):
            token = self.client.post(first, params).context["live_ticket"]
            paid = dict(params, action="generate", live_ticket=token)
            self.assertEqual(self.client.post(second, paid).status_code, 400)
            self.assertContains(self.client.post(first, paid), "Generation queued")
            paid["live_ticket"] = self.client.post(url, params).context["live_ticket"]
            self.assertContains(self.client.post(url, paid), "Already submitted")
        self.assertEqual(GenerationJob.objects.exclude(pk=self.job.pk).get().parent_output, self.rows[0])
        self.assertEqual(SpendEntry.objects.count(), 3)
