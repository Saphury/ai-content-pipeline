"""Exercise the R2 adapter against an isolated filesystem, without an SDK connection."""
from io import BytesIO
from unittest.mock import patch

from media_assets.storage import LocalStore, R2Store, private_store


def simulate_bucket(test):
    local = private_store()
    test.assertIsInstance(local, LocalStore)

    class Bucket:
        def put_object(self, **kwargs):
            test.assertEqual(kwargs["IfNoneMatch"], "*")
            test.assertEqual(kwargs["CacheControl"], "private, no-store")
            local.put(kwargs["Key"], kwargs["Body"], kwargs["ContentType"])

        def get_object(self, **kwargs):
            return {"Body": BytesIO(local.read(kwargs["Key"]))}

    store = R2Store(Bucket(), "offline")
    test.enterContext(patch.object(R2Store, "configured", return_value=store))
