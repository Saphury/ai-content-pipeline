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
