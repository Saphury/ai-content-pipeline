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

    def test_engine_guidance(self):
        for kind, expected, other in [
            ("image", "guide composition", "camera movement"),
            ("video", "camera movement", "guide composition"),
        ]:
            response = self.client.get(f"/create/{kind}/")
            self.assertContains(response, expected)
            self.assertNotContains(response, other)
        self.assertFalse(SpendEntry.objects.exists())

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
        data = dict(candidates=1, resolution="1K", aspect_ratio="4:5", output_format="PNG", source_role="guide", prompt="<script>test</script>", instructions="Sunlight")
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
        page = self.client.post(path, dict(prompt="Move slowly", candidates=1, source_role="guide", resolution="720P", aspect_ratio="9:16", duration=5, audio="On"))
        self.assertContains(page, "Previously used")
        self.assertContains(page, "Carousel slide 2")
        self.assertContains(page, "Draft preview")
        self.assertEqual(SourceUse.objects.count(), 1)
        self.assertFalse(SpendEntry.objects.exists())

    def test_image_estimates_and_invalid_choices(self):
        params = dict(prompt="Study", candidates=4, resolution="4K", aspect_ratio="4:5",
                      output_format="PNG", source_role="reference", credits=0)
        page = self.client.post(self.path, params)
        self.assertContains(page, "USD 0.48")
        self.assertContains(page, "96 credits")
        for change in (dict(candidates=5), dict(candidates=0), dict(resolution="720P"),
                       dict(aspect_ratio="8:1"), dict(source_role="invalid"), dict(output_format="SVG")):
            self.assertEqual(self.client.post(self.path, dict(params, **change)).status_code, 400)
        self.assertFalse(SpendEntry.objects.exists())
        self.assertFalse(SourceUse.objects.exists())

    def test_wan_reference_billing(self):
        path = self.path.replace("image", "video")
        clip = self.source.original
        clip.duration_ms = 4100
        clip.save()
        params = dict(prompt="Move", candidates=2, resolution="720P", aspect_ratio="adaptive",
                      duration=5, audio="Off", source_role="reference")
        self.assertContains(self.client.post(path, params), "USD 1.60")
        self.assertContains(self.client.post(path, dict(params, source_role="guide")), "USD 0.80")
        for seconds in (1, 26, 31):
            self.assertEqual(self.client.post(path, dict(params, duration=seconds)).status_code, 400)
        clip.duration_ms = 15001
        clip.save()
        self.assertEqual(self.client.post(path, params).status_code, 400)
        self.assertContains(self.client.post(path, dict(params, source_role="guide")), "USD 0.80")
        self.assertFalse(SpendEntry.objects.exists())
        self.assertFalse(SourceUse.objects.exists())

    def test_image_limit_includes_source(self):
        for index in range(8):
            self.client.post("/models/1/references/", dict(pose="new", label=f"View {index}",
                previous=0, image=image(picture(size=(70+index, 28)))))
        keys = list(ReferenceVersion.objects.values_list("pk", flat=True))
        self.assertEqual(len(keys), 8)
        params = dict(prompt="Portrait", candidates=1, resolution="2K", aspect_ratio="auto",
                      output_format="JPG", source_role="reference", references=keys)
        self.assertContains(self.client.post(self.path, params), "up to 8 images", status_code=400)
        self.assertContains(self.client.post(self.path, dict(params, source_role="guide")), "USD 0.09")

    def test_local_assistance_reuses_facts_without_replacing_prompt(self):
        from django.core.cache import cache
        from unittest.mock import patch
        cache.clear()
        params = dict(action="assist", candidates=1, resolution="1K", aspect_ratio="9:16",
                      output_format="PNG", source_role="guide", prompt="Existing text",
                      instructions="Evening sun")
        first = self.client.post(self.path, params)
        self.assertContains(first, "New analysis")
        self.assertIn("Evening sun", first.context["proposal"])
        self.assertEqual(first.context["form"]["prompt"].value(), "Existing text")
        with patch("media_assets.assistance.fetch_image") as read:
            other = self.client.post(self.path.replace("model=1", "model=3"),
                                     dict(params, instructions="Moonlight", prompt=""))
            self.assertContains(other, "Reused analysis")
            self.assertIn("Moonlight", other.context["proposal"])
            self.assertNotContains(other, "Evening sun")
            read.assert_not_called()
        self.assertFalse(SourceUse.objects.exists())
        self.assertFalse(SpendEntry.objects.exists())

    def test_local_clip_assistance(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        from media_assets.videos import sample_clip
        self.client.post("/sources/", dict(profile=1, route="generate", platform="manual",
            image=SimpleUploadedFile("clip.mp4", sample_clip(), "video/mp4")))
        clip = Source.objects.get(original__duration_ms=4000)
        page = self.client.post(f"/create/video/?model=1&source={clip.pk}", dict(
            action="assist", candidates=1, source_role="reference", resolution="720P",
            aspect_ratio="9:16", duration=5, audio="Off"))
        self.assertContains(page, "first frame")
        self.assertIn("5-second video", page.context["proposal"])
        self.assertFalse(SourceUse.objects.exists())
        self.assertFalse(SpendEntry.objects.exists())

    def finish_fixture(self, record, raw):
        import json
        from media_assets import structured
        _, job = structured.identity(record)
        SpendEntry.objects.create(job=job, provider="Kie.ai", model_name=structured.MODEL,
                                  endpoint="structured-analysis", reserved=".01", estimate=".01")
        candidate = {"content": {"parts": [{"text": raw}]}, "finishReason": "STOP"}
        structured.complete(self.owner, record, [
            "data: " + json.dumps({"candidates": [candidate]}),
            'data: {"usageMetadata":{"totalTokenCount":100},"credits_consumed":0.06}',
            "data: [DONE]"])

    def test_structured_editor(self):
        self.finish_fixture(self.source.original,
            '{"scene":"Beach at dawn.","motion":"","audio":"","uncertainty":"Check clouds."}')
        params = dict(action="assist", candidates=1, resolution="1K", aspect_ratio="9:16",
                      output_format="PNG", source_role="guide", prompt="My draft", instructions="Rain")
        for model, change in [(1, "Rain"), (3, "Snow")]:
            page = self.client.post(self.path.replace("model=1", f"model={model}"),
                                    dict(params, instructions=change))
            self.assertContains(page, "Check clouds.")
            self.assertEqual(page.context["form"]["prompt"].value(), "My draft")
            proposal = page.context["proposal"]
            self.assertIn("Beach at dawn.", proposal)
            self.assertIn(change, proposal)
            self.assertNotIn("Check clouds", proposal)
        review = self.client.post(self.path, dict(params, action="review", prompt=proposal+" Edited"))
        self.assertContains(review, "Edited")
        self.assertEqual(SpendEntry.objects.count(), 1)
        self.assertFalse(SourceUse.objects.exists())

    def test_invalid_structured_result_preserves_charge(self):
        from decimal import Decimal
        from media_assets.models import SourceAnalysis
        with self.assertRaises(ValueError):
            self.finish_fixture(self.source.original, '{"scene":"A","scene":"B","motion":"","audio":"","uncertainty":""}')
        self.assertFalse(SourceAnalysis.objects.exists())
        self.assertEqual(SpendEntry.objects.get().actual, Decimal(".000300"))

    def test_structured_clip(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        from media_assets.videos import sample_clip
        self.client.post("/sources/", dict(profile=1, route="generate", platform="manual",
            image=SimpleUploadedFile("clip.mp4", sample_clip(), "video/mp4")))
        clip = Source.objects.get(original__duration_ms=4000)
        self.finish_fixture(clip.original,
            '```json\n{"scene":"Forest.","motion":"Pan left.","audio":"Birdsong.","uncertainty":"Timing approximate."}\n```')
        for audio in ("On", "Off"):
            page = self.client.post(f"/create/video/?model=1&source={clip.pk}", dict(
                action="assist", candidates=1, source_role="guide", resolution="720P",
                aspect_ratio="9:16", duration=5, audio=audio))
            self.assertContains(page, "Timing approximate.")
            self.assertIn("Pan left.", page.context["proposal"])
            self.assertEqual("Birdsong." in page.context["proposal"], audio == "On")

    def test_gemini_markdown_boundaries(self):
        from media_assets.structured import parse_response
        body = '{"scene":"Beach","motion":"","audio":"","uncertainty":""}'
        block = f"```json\r\n{body}\r\n```"
        self.assertEqual(parse_response(block, False), parse_response(body, False))
        for invalid in (block + " extra", "intro " + block, block[:-3], block + "\n" + block,
                        block.replace('"Beach"', '"Beach","scene":"Dunes"'), " " * 32769 + block):
            with self.assertRaises(ValueError):
                parse_response(invalid, False)

    def test_reviewed_queue(self):
        from media_assets.models import GenerationJob
        from media_assets.job_queue import check_next
        params = dict(candidates=2, resolution="1K", aspect_ratio="9:16",
                      output_format="PNG", source_role="guide", prompt="Reviewed")
        page = self.client.post(self.path, params)
        self.assertContains(page, "Queue offline check")
        self.assertFalse(GenerationJob.objects.exists())
        params.update(action="queue", review_ticket=page.context["review_ticket"])
        self.assertEqual(self.client.post(self.path, dict(params, prompt="Changed")).status_code, 400)
        self.assertFalse(GenerationJob.objects.exists())
        self.assertContains(self.client.post(self.path, params), "Offline check queued")
        self.assertContains(self.client.post(self.path, params), "Already saved")
        job = GenerationJob.objects.get()
        self.assertEqual(job.snapshot["inputs"]["prompt"], "Reviewed")
        self.assertEqual(check_next().status, "checked")
        self.assertIsNone(check_next())
        self.assertContains(self.client.get("/create/image/"), "Checked")
        self.assertFalse(SpendEntry.objects.exists())
        self.assertFalse(SourceUse.objects.exists())

    def test_offline_provider_inputs(self):
        from media_assets.models import GenerationJob
        from media_assets.generation_plan import dry_requests
        from media_assets.job_queue import check_next
        self.client.post("/models/1/references/", dict(
            pose="face", previous=0, image=image(picture(size=(300, 300)))))
        ref = ReferenceVersion.objects.get()
        for mode in ("image", "video"):
            path = self.path.replace("/image/", f"/{mode}/")
            params = dict(candidates=4, aspect_ratio="9:16", source_role="guide", references=[ref.pk],
                          prompt="Final text", instructions="Private notes")
            if mode == "image":
                params.update(resolution="4K", output_format="JPG")
            else:
                params.update(resolution="720P", duration=5, audio="Off")
            review = self.client.post(path, params)
            params.update(action="queue", review_ticket=review.context["review_ticket"])
            self.client.post(path, params)
            job = check_next()
            self.assertEqual(job.status, "checked")
            plan = dry_requests(job)
            self.assertEqual(len(set(key for key, _ in plan)), 4)
            self.assertEqual(plan, dry_requests(GenerationJob.objects.get(pk=job.pk)))
            body = plan[0][1]["input"]
            self.assertNotIn("Private notes", str(body))
            self.assertNotIn("source", str(body))
            self.assertEqual(body["prompt"], "Final text")
            if mode == "image":
                self.assertEqual(body["output_format"], "jpg")
                self.assertEqual(len(body["image_input"]), 1)
            else:
                self.assertFalse(body["audio"])
                self.assertEqual(len(body["reference_image_urls"]), 1)
        self.assertFalse(SpendEntry.objects.exists())

    def test_clip_reference_plan(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        from media_assets.videos import sample_clip
        from media_assets.job_queue import check_next
        from media_assets.generation_plan import dry_requests
        self.client.post("/sources/", dict(profile=1, route="generate", platform="manual",
            image=SimpleUploadedFile("clip.mp4", sample_clip(), "video/mp4")))
        clip = Source.objects.get(original__duration_ms=4000)
        path = f"/create/video/?model=1&source={clip.pk}"
        params = dict(candidates=1, aspect_ratio="9:16", source_role="reference",
                      prompt="Move slowly", resolution="720P", duration=5, audio="On")
        page = self.client.post(path, params)
        self.client.post(path, dict(params, action="queue", review_ticket=page.context["review_ticket"]))
        job = check_next()
        self.assertEqual(job.status, "checked")
        body = dry_requests(job)[0][1]["input"]
        self.assertTrue(body["audio"])
        self.assertEqual(body["reference_video_urls"], ["https://offline.invalid/source.mp4"])
        self.assertNotIn("reference_image_urls", body)
        self.assertFalse(SourceUse.objects.exists())

    def test_changed_master_blocks_offline_check(self):
        from media_assets.job_queue import check_next
        from unittest.mock import patch
        self.client.post("/models/1/references/", dict(
            pose="face", previous=0, image=image(picture(size=(300, 300)))))
        ref = ReferenceVersion.objects.get()
        params = dict(candidates=1, aspect_ratio="9:16", source_role="guide",
                      references=[ref.pk], prompt="Reviewed", resolution="1K", output_format="PNG")
        page = self.client.post(self.path, params)
        self.client.post(self.path, dict(params, action="queue", review_ticket=page.context["review_ticket"]))
        with patch("media_assets.storage.LocalStore.read", return_value=b"x" * ref.original.size_bytes):
            self.assertEqual(check_next().status, "blocked")
        self.assertFalse(SpendEntry.objects.exists())
        self.assertFalse(SourceUse.objects.exists())

    def paid_review(self, count=1):
        self.enterContext(self.settings(KIE_GENERATION_ENABLED=True, DAILY_SPEND_USD="1",
            MONTHLY_SPEND_USD="2", KIE_DAILY_USD="1", KIE_MONTHLY_USD="1"))
        params = dict(candidates=count, resolution="1K", aspect_ratio="9:16",
                      output_format="PNG", source_role="reference", prompt="Reviewed")
        page = self.client.post(self.path, params)
        params.update(action="generate", live_ticket=page.context["live_ticket"])
        return params

    def test_paid_review_and_delivery(self):
        from unittest.mock import patch
        from media_assets.dispatch import advance
        from media_assets.models import GenerationJob, GenerationOutput
        params = self.paid_review(2)
        self.assertEqual(self.client.post(self.path, dict(params, prompt="Changed")).status_code, 400)
        with self.settings(KIE_DAILY_USD=".10"):
            self.assertEqual(self.client.post(self.path, params).status_code, 400)
        self.assertFalse(SpendEntry.objects.exists())
        self.assertContains(self.client.post(self.path, params), "Generation queued")
        self.assertContains(self.client.post(self.path, params), "Already submitted")
        job = GenerationJob.objects.get()
        def result(task):
            return dict(taskId=task, model="nano-banana-pro", state="success", creditsConsumed=18,
                        resultJson='{"resultUrls":["https://tempfile.aiquickdraw.com/test"]}')
        with patch("media_assets.dispatch.api", side_effect=[
                {"downloadUrl": "https://tempfile.redpandaai.co/test"}, {"taskId":"one"}, {"taskId":"two"},
                result("one"), result("two"), result("one")]) as api, patch(
                "media_assets.dispatch.download", side_effect=[TimeoutError, picture("JPEG"), picture()]):
            self.assertEqual(advance(job), "running")
            self.assertFalse(SourceUse.objects.exists())
            self.assertEqual(advance(job), "retry_read")
            self.assertEqual(advance(job), "complete")
            self.assertEqual(advance(job), "complete")
            self.assertEqual(api.call_count, 6)
        self.assertTrue(GenerationOutput.objects.filter(content_type="image/jpeg").exists())
        self.assertEqual(GenerationOutput.objects.count(), 2)
        self.assertEqual(SourceUse.objects.count(), 1)
        self.assertEqual(SpendEntry.objects.filter(actual="0.09").count(), 2)

    def test_uncertain_never_reposts(self):
        from unittest.mock import patch
        from media_assets.dispatch import advance
        from media_assets.models import GenerationJob
        self.client.post(self.path, self.paid_review())
        job = GenerationJob.objects.get()
        with patch("media_assets.dispatch.api", side_effect=[
                {"downloadUrl":"https://tempfile.redpandaai.co/test"}, TimeoutError]) as api:
            self.assertEqual(advance(job), "uncertain")
            self.assertEqual(advance(job), "uncertain")
            self.assertEqual(api.call_count, 2)
        self.assertIsNone(SpendEntry.objects.get().actual)
        self.assertFalse(SourceUse.objects.exists())

    def test_failed_delivery_and_provider_failure(self):
        from unittest.mock import patch
        from media_assets.dispatch import advance
        from media_assets.models import GenerationJob
        self.client.post(self.path, self.paid_review())
        job = GenerationJob.objects.get()
        with patch("media_assets.dispatch.api", side_effect=[
                {"downloadUrl":"https://tempfile.redpandaai.co/test"}, {"taskId":"test"},
                dict(taskId="test", model="nano-banana-pro", state="fail", creditsConsumed=0)]):
            self.assertEqual(advance(job), "running")
            self.assertEqual(advance(job), "failed")
            self.assertEqual(advance(job), "failed")
        self.assertTrue(job.reason)
        self.assertEqual(SpendEntry.objects.get().actual, 0)
        self.assertFalse(SourceUse.objects.exists())

    def test_live_disabled_after_review(self):
        params = self.paid_review()
        with self.settings(KIE_GENERATION_ENABLED=False):
            self.assertEqual(self.client.post(self.path, params).status_code, 400)
        self.assertFalse(SpendEntry.objects.exists())

    def test_batch_limits_explained_before_submission(self):
        params = self.paid_review(2)
        for setting, label in [("DAILY_SPEND_USD", "daily application"),
                               ("MONTHLY_SPEND_USD", "monthly application"),
                               ("KIE_DAILY_USD", "daily Kie.ai"),
                               ("KIE_MONTHLY_USD", "monthly Kie.ai")]:
            with self.settings(**{setting: ".10"}):
                self.assertContains(self.client.post(self.path, params),
                                    f"{label} limit would be exceeded", status_code=400)
                self.assertFalse(SpendEntry.objects.exists())

    def test_multiple_uploaded_masters_shared_by_candidates(self):
        from media_assets.dispatch import advance, GenerationJob
        from unittest.mock import patch
        for pose, size in (("face", 300), ("upper", 400)):
            self.client.post("/models/1/references/", dict(
                pose=pose, previous=0, image=image(picture(size=(size, size)))))
        params = self.paid_review(2)
        params.pop("action")
        params.update(source_role="guide", references=list(
            ReferenceVersion.objects.order_by("pose").values_list("pk", flat=True)))
        page = self.client.post(self.path, params)
        params.update(action="generate", live_ticket=page.context["live_ticket"])
        self.client.post(self.path, params)
        urls = ["https://tempfile.redpandaai.co/one", "https://tempfile.redpandaai.co/two"]
        with patch("media_assets.dispatch.api", side_effect=[
                {"downloadUrl": u} for u in urls] + [{"taskId":"one"}, {"taskId":"two"}]) as api:
            self.assertEqual(advance(GenerationJob.objects.get()), "running")
            self.assertEqual(api.call_count, 4)
            for call in api.call_args_list[2:]:
                self.assertEqual(call.args[1]["input"]["image_input"], urls)
        self.assertFalse(SourceUse.objects.exists())

    def test_video_reference_submission_and_cost(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        from media_assets.videos import sample_clip
        from media_assets.dispatch import advance, GenerationJob
        from unittest.mock import patch
        from decimal import Decimal
        self.client.post("/sources/", dict(profile=1, route="generate", platform="manual",
            image=SimpleUploadedFile("clip.mp4", sample_clip(), "video/mp4")))
        clip = Source.objects.get(original__duration_ms=4000)
        path = f"/create/video/?model=1&source={clip.pk}"
        with self.settings(KIE_GENERATION_ENABLED=True, DAILY_SPEND_USD="1",
                           MONTHLY_SPEND_USD="2", KIE_DAILY_USD="1", KIE_MONTHLY_USD="1"):
            params = dict(candidates=1, aspect_ratio="9:16", source_role="reference",
                          prompt="Move slowly", resolution="480P", duration=2, audio="On")
            page = self.client.post(path, params)
            self.client.post(path, dict(params, action="generate", live_ticket=page.context["live_ticket"]))
            url = "https://tempfile.redpandaai.co/test.mp4"
            with patch("media_assets.dispatch.api", side_effect=[
                    {"downloadUrl":url}, {"taskId":"test"}]) as api:
                self.assertEqual(advance(GenerationJob.objects.get()), "running")
                self.assertTrue(api.call_args_list[0].args[1]["base64Data"].startswith("data:video/mp4;"))
                body = api.call_args.args[1]["input"]
                self.assertEqual(body["reference_video_urls"], [url])
                self.assertNotIn("reference_image_urls", body)
            self.assertEqual(SpendEntry.objects.get().reserved, Decimal(".24"))
            self.assertFalse(SourceUse.objects.exists())

    def test_restart_after_claim_without_receipt_stops_batch(self):
        from unittest.mock import patch
        from media_assets.dispatch import advance, GenerationJob, candidate_plan
        self.client.post(self.path, self.paid_review(2))
        job = GenerationJob.objects.get()
        key = candidate_plan(job)[0][0]
        SpendEntry.objects.filter(pk=key).update(result="unknown")
        with patch("media_assets.dispatch.api") as provider:
            self.assertEqual(advance(GenerationJob.objects.get()), "uncertain")
            provider.assert_not_called()
        self.assertEqual(SpendEntry.objects.filter(actual=None).count(), 2)
        self.assertFalse(SourceUse.objects.exists())

    def test_restart_after_private_write_before_database_commit(self):
        from unittest.mock import patch
        from media_assets.dispatch import advance, GenerationJob, GenerationOutput, candidate_plan
        from media_assets.storage import private_store
        from media_assets.spending import reconcile
        self.client.post(self.path, self.paid_review())
        job = GenerationJob.objects.get()
        key = candidate_plan(job)[0][0]
        SpendEntry.objects.filter(pk=key).update(provider_run="existing")
        reconcile(key, "succeeded", "0.09")
        data = picture()
        private_store().put("media/" + key.hex, data, "image/png")
        result = dict(taskId="existing", model="nano-banana-pro", state="success",
                      creditsConsumed=18, resultJson='{"resultUrls":["https://tempfile.aiquickdraw.com/test"]}')
        with patch("media_assets.dispatch.api", return_value=result) as api, patch(
                "media_assets.dispatch.download", return_value=data):
            self.assertEqual(advance(GenerationJob.objects.get()), "complete")
            self.assertEqual(advance(GenerationJob.objects.get()), "complete")
            api.assert_called_once_with("jobs/recordInfo?taskId=existing")
        self.assertEqual(GenerationOutput.objects.count(), 1)
        self.assertEqual(SourceUse.objects.count(), 1)
