from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier
from unittest.mock import patch

from django.db import connections
from django.test import SimpleTestCase, TransactionTestCase
from PIL import Image

from accounts.models import User
from media_assets import assistance, gemini
from media_assets.models import Source, SourceAnalysis, SpendEntry, SourceUse
from profiles.models import Profile
from .test_media import image


class OfflineContract(SimpleTestCase):
    def test_fixture(self):
        data = BytesIO()
        Image.new("RGB", (32, 32), "blue").save(data, "JPEG")
        request = gemini.image_request(data.getvalue())
        self.assertEqual(request["contents"][0]["parts"][1]["inline_data"]["mime_type"], "image/jpeg")
        events = [
            'data: {"candidates":[{"content":{"parts":[{"thought":true,"text":"skip"},{"text":"Blue "}]}}]}',
            'data: {"candidates":[{"content":{"parts":[{"text":"sky"}]},"finishReason":"STOP"}]}',
            'data: {"usageMetadata":{"totalTokenCount":50},"credits_consumed":0.01}',
            'data: [DONE]',
        ]
        self.assertEqual(gemini.read_stream(events), ("Blue sky", Decimal("0.01")))
        for invalid in (events[:-1], events[:2]+events[-1:], events[:1]+events[2:],
                        ['data: {"error":"failed"}'], [events[1].replace("STOP","MAX_TOKENS"), *events[2:]]):
            with self.assertRaises(ValueError):
                gemini.read_stream(invalid)


class AnalysisCache(TransactionTestCase):
    def test_concurrent_and_failed_analysis(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(self.settings(PRIVATE_MEDIA_ROOT=root))
        owner = User.objects.create_user("owner", is_owner=True)
        Profile.objects.get_or_create(pk=1, defaults={"name": "Example"})
        self.client.force_login(owner)
        self.client.post("/sources/", dict(profile=1, route="generate", platform="manual", image=image()))
        record = Source.objects.get().original
        with patch.object(assistance, "inspect_source", side_effect=OSError):
            with self.assertRaises(OSError):
                assistance.observations(owner, record)
        self.assertFalse(SourceAnalysis.objects.exists())
        gate = Barrier(2, timeout=5)

        def check(_):
            try:
                gate.wait()
                return assistance.observations(owner, record)[1]
            finally:
                connections.close_all()

        with patch.object(assistance, "inspect_source", wraps=assistance.inspect_source) as inspect:
            with ThreadPoolExecutor(2) as pool:
                self.assertEqual(sorted(pool.map(check, range(2))), [False, True])
            inspect.assert_called_once()
        with patch.object(assistance, "LOCAL_CONFIG", "local:v2"):
            self.assertFalse(assistance.observations(owner, record)[1])
        self.assertEqual(SourceAnalysis.objects.count(), 2)
        self.assertFalse(SpendEntry.objects.exists())
        self.assertFalse(SourceUse.objects.exists())


class AnalysisSpend(TransactionTestCase):
    def setUp(self):
        from media_assets.analysis_spend import simulate
        self.enterContext(self.settings(
            PRIVATE_MEDIA_ROOT=Path(self.enterContext(TemporaryDirectory())),
            DAILY_SPEND_USD="1", MONTHLY_SPEND_USD="2",
            KIE_DAILY_USD=".02", KIE_MONTHLY_USD=".03"))
        owner = User.objects.create_user("owner", is_owner=True)
        Profile.objects.get_or_create(pk=1, defaults={"name": "Example"})
        self.client.force_login(owner)
        self.client.post("/sources/", dict(profile=1, route="generate", platform="manual", image=image()))
        record = Source.objects.get().original
        self.submit = lambda stream: simulate(owner, record, stream)

    def events(self, request, credits="0.01"):
        self.assertTrue(connections["default"].get_autocommit())
        self.assertEqual(SpendEntry.objects.get().result, "pending")
        return [
            'data: {"candidates":[{"content":{"parts":[{"text":"sky"}]},"finishReason":"STOP"}]}',
            'data: {"usageMetadata":{"totalTokenCount":50},"credits_consumed":' + credits + '}',
            'data: [DONE]',
        ]

    def test_concurrent(self):
        from media_assets.spending import SpendBlocked
        gate = Barrier(2, timeout=5)

        def first(request):
            gate.wait()
            gate.wait()
            return self.events(request)

        def worker():
            try:
                return self.submit(first)
            finally:
                connections.close_all()

        with ThreadPoolExecutor(1) as pool:
            pending = pool.submit(worker)
            gate.wait()
            with self.assertRaisesRegex(SpendBlocked, "already recorded"):
                self.submit(self.fail)
            gate.wait()
            result = pending.result()
        self.assertEqual(result["description"], "sky")
        self.assertEqual(self.submit(self.fail), result)
        self.assertEqual(SpendEntry.objects.get().actual, Decimal(".00005"))
        self.assertFalse(SourceUse.objects.exists())

    def test_unknown(self):
        from media_assets.spending import SpendBlocked
        with self.assertRaisesRegex(SpendBlocked, "unresolved"):
            self.submit(lambda req: self.events(req)[:-1])
        with self.assertRaisesRegex(SpendBlocked, "already recorded"):
            self.submit(self.fail)
        entry = SpendEntry.objects.get()
        self.assertIsNone(entry.actual)
        self.assertEqual(entry.result, "unknown")
        self.assertFalse(SourceAnalysis.objects.exists())

    def test_limits(self):
        from media_assets.spending import SpendBlocked
        for key in ("DAILY_SPEND_USD", "MONTHLY_SPEND_USD", "KIE_DAILY_USD", "KIE_MONTHLY_USD"):
            with self.settings(**{key: 0}), self.assertRaisesRegex(SpendBlocked, "budget"):
                self.submit(self.fail)
        with self.settings(PRODUCTION=True), self.assertRaises(SpendBlocked):
            self.submit(self.fail)
        self.assertFalse(SpendEntry.objects.exists())

    def test_overrun(self):
        from media_assets.spending import SpendBlocked
        self.submit(lambda req: self.events(req, "3"))
        self.assertEqual(SpendEntry.objects.get().actual, Decimal(".015"))
        with patch.object(gemini, "IMAGE_INSTRUCTION", "new"), self.settings(KIE_DAILY_USD=".03"):
            with self.assertRaisesRegex(SpendBlocked, "overrun"):
                self.submit(self.fail)

    def test_timeout(self):
        from media_assets.spending import SpendBlocked

        def timeout(request):
            raise TimeoutError("private detail")

        with self.assertRaises(SpendBlocked) as error:
            self.submit(timeout)
        self.assertNotIn("private detail", str(error.exception))
        self.assertEqual(SpendEntry.objects.get().result, "unknown")

    def test_cache_write_failure(self):
        from media_assets.spending import SpendBlocked
        with patch.object(SourceAnalysis.objects, "create", side_effect=OSError):
            with self.assertRaisesRegex(SpendBlocked, "Billing recorded"):
                self.submit(self.events)
        self.assertFalse(SourceAnalysis.objects.exists())
        self.assertEqual(SpendEntry.objects.get().actual, Decimal(".00005"))
        with self.assertRaisesRegex(SpendBlocked, "already recorded"):
            self.submit(self.fail)


class TrialPreflight(SimpleTestCase):
    def test_synthetic_only(self):
        from base64 import b64decode
        from media_assets.gemini_trial import trial_request
        endpoint, body = trial_request()
        self.assertTrue(endpoint.startswith("https://api.kie.ai/gemini/"))
        self.assertEqual(set(body), {"contents", "stream", "generationConfig"})
        self.assertEqual(body["generationConfig"]["thinkingConfig"],
                         {"includeThoughts": False, "thinkingLevel": "low"})
        content, = body["contents"]
        prompt, part = content["parts"]
        self.assertIn("50 words", prompt["text"])
        with Image.open(BytesIO(b64decode(part["inline_data"]["data"], validate=True))) as preview:
            self.assertEqual(preview.size, (256, 192))
            self.assertFalse(preview.getexif())
            self.assertGreater(preview.getpixel((70, 96))[0], 240)
            self.assertGreater(preview.getpixel((185, 96))[2], 240)

    def test_illustration(self):
        from media_assets.gemini_trial import illustrative_usd
        self.assertEqual(illustrative_usd(1000, 200), Decimal(".000450"))
        with self.assertRaises(ValueError):
            illustrative_usd(-1, 200)


class OneStillTrial(TransactionTestCase):
    def test_once(self):
        from scripts.gemini_still_trial import run
        from media_assets.spending import SpendBlocked
        with self.settings(DAILY_SPEND_USD="1", MONTHLY_SPEND_USD="2"), patch(
                "scripts.gemini_still_trial.build_opener") as factory:
            send = factory.return_value.open
            send.side_effect = [
                BytesIO(b'{"code":200,"data":10}'),
                BytesIO(b'data: {"candidates":[{"content":{"parts":[{"text":"red circle"}]},"finishReason":"STOP"}]}\n'
                        b'data: {"usageMetadata":{"totalTokenCount":100},"credits_consumed":0.1}\ndata: [DONE]'),
                BytesIO(b'{"code":200,"data":9.9}')]
            self.assertEqual(run("fixture"), ("red circle", Decimal("0.1"), Decimal("0.1")))
            with self.assertRaises(SpendBlocked):
                run("fixture")
            self.assertEqual([c.args[0].get_method() for c in send.call_args_list], ["GET", "POST", "GET"])
            self.assertEqual(SpendEntry.objects.get().actual, Decimal(".0005"))

    def test_video_trial(self):
        from base64 import b64decode
        import subprocess
        from scripts.gemini_still_trial import run_video, VIDEO_JOB, JOB
        from media_assets.spending import SpendBlocked
        from django.utils import timezone
        SpendEntry.objects.create(job=JOB, reconciled_at=timezone.now(), provider="Kie.ai", actual=".0003", reserved=".01",
                                  estimate=".01", result="succeeded")
        with self.settings(DAILY_SPEND_USD="1", MONTHLY_SPEND_USD="2"), patch(
                "scripts.gemini_still_trial.build_opener") as factory:
            send = factory.return_value.open
            send.side_effect = [BytesIO(b'{"code":200,"data":10}'), TimeoutError()]
            with self.assertRaises(TimeoutError):
                run_video("fixture")
            with self.assertRaises(SpendBlocked):
                run_video("fixture")
            self.assertEqual(send.call_count, 2)
            self.assertEqual(SpendEntry.objects.get(pk=VIDEO_JOB).result, "unknown")
            import json
            prompt, part = json.loads(send.call_args.args[0].data)["contents"][0]["parts"]
            self.assertNotIn("apples", prompt["text"])
            self.assertEqual(part["inline_data"]["mime_type"], "video/mp4")
            data = b64decode(part["inline_data"]["data"], validate=True)
            with TemporaryDirectory() as folder:
                path = Path(folder) / "clip.mp4"
                path.write_bytes(data)

                def decode(*options):
                    return subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(path),
                                                    *options, "pipe:1"], timeout=10)

                pixels = decode("-f", "rawvideo", "-pix_fmt", "rgb24")
                size = 320 * 240 * 3
                self.assertEqual(len(pixels), size * 72)
                for i, x, y in [(0, 40, 120), (35, 285, 120), (36, 160, 49), (71, 160, 189)]:
                    offset = i * size + (y * 320 + x) * 3
                    r, g, b = pixels[offset:offset + 3]
                    self.assertGreater(r, 230)
                    self.assertEqual(g > 230, i >= 36)
                    self.assertLess(b, 20)
                audio = decode("-f", "s16le", "-ar", "16000", "-ac", "1")
                samples = memoryview(audio).cast("h")
                self.assertGreater(max(samples[8000:40000]), 200)
                self.assertLess(max(samples[48000:64000]), 50)
                tone = samples[68800:75200]
                crossings = sum(a <= 0 < b for a, b in zip(tone, tone[1:]))
                self.assertAlmostEqual(crossings / .4, 880, delta=10)


class DevelopmentKey(SimpleTestCase):
    def test_reuse_and_isolation(self):
        from media_assets import kie_development as dev
        with TemporaryDirectory() as root:
            path = Path(root) / "kie"
            path.write_text("offline-fixture-only")
            path.chmod(0o600)
            with patch.object(dev, "KEY_FILE", path):
                self.assertEqual(dev.development_key(), "offline-fixture-only")
                self.assertEqual(dev.development_key(), "offline-fixture-only")
                with self.settings(PRODUCTION=True), self.assertRaises(PermissionError):
                    dev.development_key()
                path.chmod(0o644)
                with self.assertRaises(PermissionError):
                    dev.development_key()


class CachedPrompt(SimpleTestCase):
    def test_variations_keep_analysis_separate(self):
        facts = dict(scene="Red circle on white.", motion="Move right, then cut to black.",
                     audio="A short beep.")
        original = facts.copy()
        settings = dict(aspect_ratio="9:16", duration=6, source_role="guidance",
                        instructions="Use blue instead.", audio="On")
        video = assistance.suggest(facts, settings, ["front"], True, True)
        for detail in (*facts.values(), "front", "Use blue instead."):
            self.assertIn(detail, video)
        settings.update(audio="Off", instructions="Use green instead.")
        muted = assistance.suggest(facts, settings, [], True, True)
        self.assertIn("silent", muted)
        self.assertNotIn("beep", muted)
        self.assertNotIn("blue", muted)
        still = assistance.suggest(facts, settings, [], False, True)
        self.assertIn(facts["scene"], still)
        self.assertNotIn("Move right", still)
        self.assertNotIn("beep", still)
        settings.update(source_role="reference")
        edit = assistance.suggest(facts, settings, [], True, True)
        self.assertIn("supplied clip", edit)
        self.assertNotIn(facts["scene"], edit)
        self.assertEqual(facts, original)


class ExplicitAnalysis(TransactionTestCase):
    def setUp(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(self.settings(PRIVATE_MEDIA_ROOT=root, KIE_ANALYSIS_ENABLED=True,
                                        KIE_DAILY_USD=".02", KIE_MONTHLY_USD=".03",
                                        DAILY_SPEND_USD="1", MONTHLY_SPEND_USD="2"))
        self.client.force_login(User.objects.create_user("owner", is_owner=True))
        Profile.objects.get_or_create(pk=1, defaults={"name": "Example"})
        self.client.post("/sources/", dict(profile=1, route="generate", platform="manual", image=image()))
        self.path = f"/create/image/?model=1&source={Source.objects.get().pk}"
        self.data = dict(action="analyze", candidates=1, resolution="1K", aspect_ratio="9:16",
                         output_format="PNG", source_role="guide", prompt="Existing text",
                         instructions="Evening sun")
        self.key = self.enterContext(patch("media_assets.analysis_request.development_key", return_value="fixture"))
        self.network = self.enterContext(patch("media_assets.analysis_request.build_opener"))
        self.send = self.network.return_value.open
        self.data["ticket"] = self.client.get(self.path).context["analysis_ticket"]

    def test_explicit_only(self):
        for action in ("assist", "review"):
            self.client.post(self.path, dict(self.data, action=action))
        self.client.post(self.path, dict(self.data, ticket="wrong"))
        with self.settings(KIE_ANALYSIS_ENABLED=False):
            self.assertNotContains(self.client.get(self.path), "Analyze with Gemini")
            self.assertEqual(self.client.post(self.path, self.data).status_code, 400)
        self.key.assert_not_called()
        with self.settings(KIE_DAILY_USD=0):
            self.assertEqual(self.client.post(self.path, self.data).status_code, 400)
        self.send.assert_not_called()
        self.assertFalse(SpendEntry.objects.exists())

    def test_web_to_cache(self):
        import json
        facts = dict(scene="A meadow.", motion="", audio="", uncertainty="Check color.")
        event = {"candidates": [{"content": {"parts": [{"text": json.dumps(facts)}]}, "finishReason": "STOP"}]}
        self.send.return_value = BytesIO(("data: " + json.dumps(event) +
            '\ndata: {"usageMetadata":{"totalTokenCount":100},"credits_consumed":0.07}\ndata: [DONE]').encode())
        page = self.client.post(self.path, self.data)
        self.assertContains(page, "New analysis")
        self.assertContains(page, "USD 0.000350")
        self.assertIn("A meadow.", page.context["proposal"])
        self.assertEqual(page.context["form"]["prompt"].value(), "Existing text")
        self.assertNotIn(b"Evening sun", self.send.call_args.args[0].data)
        self.assertNotIn(b"Existing text", self.send.call_args.args[0].data)
        again = self.client.post(self.path, dict(self.data, instructions="Moonlight"))
        self.assertContains(again, "Reused analysis")
        self.assertIn("Moonlight", again.context["proposal"])
        self.assertNotContains(again, "Analyze with Gemini")
        self.send.assert_called_once()
        self.assertEqual(SpendEntry.objects.get().actual, Decimal(".00035"))
        self.assertFalse(SourceUse.objects.exists())

    def test_interrupted(self):
        self.send.side_effect = TimeoutError("secret")
        for _ in range(2):
            page = self.client.post(self.path, self.data)
            self.assertContains(page, "Analysis already requested", status_code=400)
            self.assertNotContains(page, "secret", status_code=400)
        self.send.assert_called_once()
        self.assertEqual(SpendEntry.objects.get().result, "unknown")

    def test_video_web_request(self):
        import json
        from django.core.files.uploadedfile import SimpleUploadedFile
        from media_assets.videos import sample_clip
        clip = sample_clip()
        self.client.post("/sources/", dict(profile=1, route="generate", platform="manual",
            image=SimpleUploadedFile("clip.mp4", clip, "video/mp4")))
        source = Source.objects.get(original__duration_ms=4000)
        path = f"/create/video/?model=1&source={source.pk}"
        data = dict(action="analyze", candidates=1, source_role="guide", resolution="720P",
                    aspect_ratio="9:16", duration=5, audio="On", ticket=self.data["ticket"])
        self.assertEqual(self.client.post(path, data).status_code, 400)
        self.send.assert_not_called()
        data["ticket"] = self.client.get(path).context["analysis_ticket"]
        facts = dict(scene="Shapes.", motion="Move left.", audio="Beep.", uncertainty="")
        event = {"candidates": [{"content": {"parts": [{"text": json.dumps(facts)}]}, "finishReason": "STOP"}]}
        self.send.return_value = BytesIO(("data: " + json.dumps(event) +
            '\ndata: {"usageMetadata":{"totalTokenCount":100},"credits_consumed":0.11}\ndata: [DONE]').encode())
        page = self.client.post(path, data)
        self.assertContains(page, "USD 0.000550")
        self.assertIn("Beep.", page.context["proposal"])
        self.assertEqual(json.loads(self.send.call_args.args[0].data)["contents"][0]["parts"][1]
                         ["inline_data"]["mime_type"], "video/mp4")
        self.send.assert_called_once()

    def test_full_speech_source_transport(self):
        from base64 import b64decode
        import json
        from django.core.files.uploadedfile import SimpleUploadedFile
        from scripts.speech_fixture import speech_clip
        from media_assets.analysis_request import supported
        from media_assets.storage import private_store
        from media_assets.structured import validate
        clip = speech_clip()
        self.assertTrue(25_000_000 <= len(clip) <= 25*1024*1024)
        self.client.post("/sources/", dict(profile=1, route="generate", platform="manual",
            image=SimpleUploadedFile("speech.mp4", clip, "video/mp4")))
        source = Source.objects.get(original__duration_ms=15000)
        path = f"/create/video/?model=1&source={source.pk}"
        data = dict(action="analyze", candidates=1, source_role="guide", resolution="720P",
                    aspect_ratio="9:16", duration=5, audio="On", ticket=self.client.get(path).context["analysis_ticket"])
        facts = dict(scene="Three colors", motion="Moving patterns", audio="Finish at the lighthouse", uncertainty="")
        event = {"candidates": [{"content": {"parts": [{"text": json.dumps(facts)}]}, "finishReason": "STOP"}]}
        self.send.return_value = BytesIO(("data: " + json.dumps(event) +
            '\ndata: {"usageMetadata":{"totalTokenCount":100},"credits_consumed":0.11}\ndata: [DONE]').encode())
        self.assertContains(self.client.post(path, data), "New analysis")
        parts = json.loads(self.send.call_args.args[0].data)["contents"][0]["parts"]
        self.assertIn("15 seconds", parts[0]["text"])
        self.assertLess(len(b64decode(parts[1]["inline_data"]["data"])), 6000000)
        self.assertEqual(private_store().read(source.original.object_key), clip)
        self.client.post(path, dict(data, instructions="Change the colors"))
        self.send.assert_called_once()
        self.assertEqual(SpendEntry.objects.count(), 1)
        self.assertFalse(SourceUse.objects.exists())
        with self.assertRaises(ValueError):
            validate(dict(facts, audio=""), True)
        source.original.duration_ms = 20001
        self.assertFalse(supported(source.original))
