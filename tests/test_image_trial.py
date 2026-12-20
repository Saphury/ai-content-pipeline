from decimal import Decimal
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.test import TransactionTestCase, override_settings
from PIL import Image

from media_assets.models import SpendEntry
from media_assets.spending import SpendBlocked
from scripts import image_trial as trial


@override_settings(DAILY_SPEND_USD="1", MONTHLY_SPEND_USD="2", KIE_DAILY_USD=".09", KIE_MONTHLY_USD=".09")
class Trial(TransactionTestCase):
    def setUp(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(self.settings(PRIVATE_MEDIA_ROOT=root))
        self.api = self.enterContext(patch.object(trial, "api"))
        self.opener = self.enterContext(patch.object(trial, "build_opener"))

    def test_resume(self):
        self.api.side_effect = [20, {"taskId": "example"},
                                dict(taskId="example", model=trial.MODEL, state="waiting"),
                                dict(taskId="example", model=trial.MODEL, state="success",
                                     creditsConsumed=18, resultJson='{"resultUrls":["https://tempfile.aiquickdraw.com/test"]}')]
        trial.submit()
        with self.assertRaises(SpendBlocked):
            trial.submit()
        self.assertEqual(trial.poll(), ("waiting", None))
        data = BytesIO()
        Image.new("RGB", (768, 1376)).save(data, "PNG")
        self.opener.return_value.open.return_value = BytesIO(data.getvalue())
        self.assertEqual(trial.poll(), ("success", (768, 1376)))
        self.assertEqual(SpendEntry.objects.get().actual, Decimal(".09"))
        self.assertEqual(trial.private_store().read(trial.KEY), data.getvalue())
        self.assertEqual(self.api.call_count, 4)

    def test_uncertain(self):
        self.api.side_effect = [20, TimeoutError()]
        with self.assertRaises(SpendBlocked):
            trial.submit()
        with self.assertRaises(SpendBlocked):
            trial.submit()
        self.assertEqual(SpendEntry.objects.get().result, "unknown")
        self.assertEqual(self.api.call_count, 2)

    def test_block_unsafe_download(self):
        for url in ["http://tempfile.aiquickdraw.com/file", "https://tempfile.aiquickdraw.com@localhost/file"]:
            with self.assertRaises(ValueError):
                trial.retrieve(url)
        self.opener.assert_not_called()
