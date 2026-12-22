"""Offline control-flow tests only. No bucket or live credentials."""
from contextlib import redirect_stdout
from io import BytesIO, StringIO
from unittest.mock import Mock, patch

from botocore.exceptions import ClientError
from django.test import SimpleTestCase

from scripts import verify_r2 as drill


class DrillTests(SimpleTestCase):
    def setUp(self):
        self.store = Mock(bucket=drill.BUCKET)
        self.store.client.list_objects_v2.return_value = {"KeyCount": 0}
        self.store.client.head_object.side_effect = ClientError(
            {"Error": {"Code": "404"}, "ResponseMetadata": {"HTTPStatusCode": 404}}, "HeadObject"
        )
        self.endpoint = "https://example.invalid"
        self.store.temporary_get.side_effect = lambda key: (
            f"{self.endpoint}/{drill.BUCKET}/{key}?X-Amz-Expires=300&X-Amz-Signature=" + "a"*64
        )
        self.store.read.side_effect = lambda key: self.store.put.call_args.args[1]
        self.calls = []
        self.expired = False
        self.sleep = self.enterContext(patch.object(drill.time, "sleep", side_effect=self.expire))
        self.enterContext(patch.object(drill, "request", side_effect=self.probe))
        self.output = self.enterContext(redirect_stdout(StringIO()))

    def expire(self, seconds):
        self.expired = True

    def probe(self, endpoint, target):
        self.calls.append(target)
        if target.endswith("a"*64) and not self.expired:
            return 200, self.store.put.call_args.args[1]
        return 403, b""

    def test_recovery_uses_original_copy_and_rechecks_access(self):
        drill.verify(self.store, self.endpoint)
        self.sleep.assert_called_once_with(310)
        self.assertEqual(len(self.calls), 5)
        self.assertEqual(self.calls[1], self.calls[3])
        self.assertEqual(self.store.put.call_count, 2)
        self.assertEqual(self.store.put.call_args_list[0], self.store.put.call_args_list[1])
        self.assertEqual(self.store.remove.call_count, 2)
        self.assertEqual(self.store.client.head_object.call_count, 2)
        self.assertNotIn("Signature", self.output.getvalue())

    def test_nonempty_or_wrong_bucket_stops_before_write(self):
        self.store.client.list_objects_v2.return_value = {"KeyCount": 1}
        with self.assertRaises(drill.CheckFailed):
            drill.verify(self.store, self.endpoint)
        self.store.bucket = "another"
        with self.assertRaises(drill.CheckFailed):
            drill.verify(self.store, self.endpoint)
        self.store.put.assert_not_called()
        self.store.remove.assert_not_called()

    def test_expiry_failure_cleans_up(self):
        self.sleep.side_effect = None
        with self.assertRaises(drill.CheckFailed):
            drill.verify(self.store, self.endpoint)
        self.store.remove.assert_called_once()

    def test_corruption_stops_before_signing(self):
        self.store.read.side_effect = None
        self.store.read.return_value = b"damaged"
        with self.assertRaises(drill.CheckFailed):
            drill.verify(self.store, self.endpoint)
        self.store.temporary_get.assert_not_called()
        self.store.remove.assert_called_once()

    def test_unconfirmed_write_never_deletes_unknown_object(self):
        self.store.put.side_effect = TimeoutError
        with self.assertRaises(TimeoutError):
            drill.verify(self.store, self.endpoint)
        self.store.remove.assert_not_called()

    def test_unsigned_requires_specific_authorization_error_for_400(self):
        with patch.object(drill, "request", return_value=(400, b"bad request")):
            with self.assertRaises(drill.CheckFailed):
                drill.check_read("Unsigned read", self.endpoint, "/", (401, 403))
        body = b"<Error><Code>InvalidArgument</Code><Message>Authorization</Message></Error>"
        with patch.object(drill, "request", return_value=(400, body)):
            drill.check_read("Unsigned read", self.endpoint, "/", (401, 403))
            with self.assertRaises(drill.CheckFailed):
                drill.check_read("Expired signature", self.endpoint, "/", (403,))

    def test_media_round_trips_and_video_ranges(self):
        video = bytes(range(100))
        self.store.client.get_object.side_effect = lambda **kw: {"Body": BytesIO(video[16:64])}
        with patch("media_assets.videos.sample_clip", return_value=video):
            drill.verify_media(self.store, self.endpoint)
        self.assertEqual(self.store.remove.call_count, 7)
        self.assertEqual(self.store.client.get_object.call_count, 3)


class ValidationTrustTests(SimpleTestCase):
    @patch.dict(drill.os.environ, {}, clear=True)
    @patch.object(drill.ssl, "get_default_verify_paths")
    def test_system_bundle_and_explicit_override(self, paths):
        paths.return_value.cafile = None
        drill.use_system_trust()
        self.assertNotIn("AWS_CA_BUNDLE", drill.os.environ)
        paths.return_value.cafile = "/system.pem"
        drill.use_system_trust()
        self.assertEqual(drill.os.environ["AWS_CA_BUNDLE"], "/system.pem")
        drill.os.environ["AWS_CA_BUNDLE"] = "/explicit.pem"
        drill.use_system_trust()
        self.assertEqual(drill.os.environ["AWS_CA_BUNDLE"], "/explicit.pem")
