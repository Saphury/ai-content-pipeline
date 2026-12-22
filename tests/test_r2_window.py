from unittest.mock import patch
from django.test import SimpleTestCase
from botocore.exceptions import ClientError
from scripts.r2_window import run, validate


class DesktopCheck(SimpleTestCase):
    def test_credential_shape(self):
        self.assertFalse(validate("a"*32, "b"*32, "c"*64))
        self.assertTrue(validate("a"*32, "b"*32, "token"))

    @patch("scripts.r2_window.checks.verify_media")
    @patch("scripts.r2_window.checks.verify")
    @patch("scripts.r2_window.checks.R2Store.configured")
    def test_failure_then_retry(self, configure, privacy, media):
        listing = configure.return_value.client.list_objects_v2
        listing.side_effect = [ClientError({"ResponseMetadata": {"HTTPStatusCode": 403},
                                            "Error": {"Message": "sensitive"}}, "ListObjectsV2"),
                               {"KeyCount": 1}, {"KeyCount": 0}]
        args = ("a"*32, "b"*32, "c"*64, lambda message: None)
        passed, detail = run(*args)
        self.assertFalse(passed)
        self.assertIn("403", detail)
        self.assertNotIn("sensitive", detail)
        self.assertFalse(run(*args)[0])
        privacy.assert_not_called()
        self.assertTrue(run(*args)[0])
        privacy.assert_called_once()
        media.assert_called_once()
