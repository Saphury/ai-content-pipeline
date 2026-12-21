from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from decimal import Decimal
from threading import Barrier
from uuid import uuid4

from django.db import connections
from django.test import TransactionTestCase, override_settings
from django.utils import timezone

from media_assets.models import SpendEntry
from media_assets.spending import SpendBlocked, reconcile, reserve_search


@override_settings(DAILY_SPEND_USD="0.50", MONTHLY_SPEND_USD="1")
class Spending(TransactionTestCase):
    def test_duplicate_and_unknown(self):
        job = uuid4()
        entry = reserve_search(job, "tiktok", 50)
        self.assertEqual(entry.estimate, Decimal("0.186"))
        self.assertEqual(entry.reserved, Decimal("0.50"))
        reconcile(job, "unknown")
        SpendEntry.objects.update(created_at=timezone.now() - timedelta(days=40))
        with self.assertRaises(SpendBlocked):
            reserve_search(uuid4(), "instagram", 1)
        reconcile(job, "failed")
        with self.assertRaises(SpendBlocked):
            reserve_search(uuid4(), "instagram", 1)
        first = reconcile(job, "failed", "0.01")
        replay = reconcile(job, "failed", "0.01")
        self.assertEqual(first.reconciled_at, replay.reconciled_at)
        with self.assertRaises(SpendBlocked):
            reconcile(job, "succeeded", "0.01")
        reserve_search(uuid4(), "reels", 10)
        with self.assertRaises(SpendBlocked):
            reserve_search(job, "instagram", 1)
        with self.assertRaises(SpendBlocked):
            reconcile(job, "failed", 0)

    def test_limits(self):
        for limit in ("0", "-1", "NaN", "bad", "0.0000001"):
            with self.settings(DAILY_SPEND_USD=limit), self.assertRaises(SpendBlocked):
                reserve_search(uuid4(), "instagram", 1)
        with self.settings(MONTHLY_SPEND_USD="0.10"), self.assertRaises(SpendBlocked):
            reserve_search(uuid4(), "instagram", 50)
        self.assertFalse(SpendEntry.objects.exists())

    def test_overage(self):
        job = uuid4()
        reserve_search(job, "reels", 10)
        reconcile(job, "succeeded", "0.51")
        with self.assertRaises(SpendBlocked):
            reserve_search(uuid4(), "instagram", 1)

    def test_concurrent(self):
        barrier = Barrier(2)

        def runner(job):
            try:
                barrier.wait(timeout=5)
                reserve_search(job, "instagram", 100)
                return True
            except SpendBlocked:
                return False
            finally:
                connections.close_all()

        with ThreadPoolExecutor(2) as pool:
            self.assertEqual(sum(pool.map(runner, [uuid4(), uuid4()])), 1)
        self.assertEqual(SpendEntry.objects.count(), 1)

    def test_probe(self):
        from unittest.mock import patch
        from media_assets.apify_probe import start, check
        url = "https://www.instagram.com/reel/demo/"
        with patch("media_assets.apify_probe.api") as api:
            api.side_effect = [{"data": {"id": "abc"}}, {"data": {
                "id": "abc", "defaultDatasetId": "def", "chargedEventCounts": {"reel": 1},
                "accountedChargedEventCounts": {"reel": 1}, "status": "SUCCEEDED", "usageTotalUsd": "0.0036"}}, [{"id": "sample"}]]
            start("dummy", "reels", url)
            self.assertIn("maxTotalChargeUsd=0.0073", api.call_args.args[1])
            self.assertEqual(check("dummy", "reels")[1], Decimal("0.0036"))
            with self.assertRaises(SpendBlocked):
                start("dummy", "reels", url)
            self.assertEqual(api.call_count, 3)

    def test_probe_unknown(self):
        from unittest.mock import patch
        from media_assets.apify_probe import start
        with patch("media_assets.apify_probe.api", side_effect=TimeoutError):
            with self.assertRaises(SpendBlocked):
                start("dummy", "instagram", "https://instagram.com/p/sample/")
        self.assertEqual(SpendEntry.objects.get().result, "unknown")

    def test_actor_error_and_delayed_charge(self):
        from unittest.mock import patch
        from media_assets.apify_probe import start, check, payload
        url = "https://www.instagram.com/reels/demo/"
        self.assertEqual(payload("instagram", "https://instagram.com/sample/p/abc/")["directUrls"],
                         ["https://www.instagram.com/p/abc/"])
        self.assertEqual(payload("reels", url)["username"], ["https://www.instagram.com/reel/demo/"])
        run = dict(id="abc", defaultDatasetId="def", status="SUCCEEDED", usageTotalUsd=0,
                   chargedEventCounts={"reel": 1}, accountedChargedEventCounts={"reel": 1})
        error = [{"error": "not_found"}]
        with patch("media_assets.apify_probe.api") as api:
            api.side_effect = [{"data": run}, {"data": run}, error,
                               {"data": dict(run, usageTotalUsd="0.0036")}, error]
            start("dummy", "reels", url)
            self.assertEqual(check("dummy", "reels"), ("failed", None, []))
            self.assertEqual(check("dummy", "reels"), ("failed", Decimal("0.0036"), []))

    def test_retest_requires_settled_failure_and_is_single_use(self):
        from unittest.mock import patch
        from media_assets.apify_probe import start, job_id
        url = "https://instagram.com/reel/example/"
        with patch("media_assets.apify_probe.api", return_value={"data": {"id": "retry"}}) as api:
            reserve_search(job_id("reels"), "reels", 1)
            reconcile(job_id("reels"), "failed")
            with self.assertRaises(SpendBlocked):
                start("dummy", "reels", url, retest=True)
            reconcile(job_id("reels"), "failed", "0.0036")
            start("dummy", "reels", url, retest=True)
            with self.assertRaises(SpendBlocked):
                start("dummy", "reels", url, retest=True)
            self.assertEqual(api.call_count, 1)

    def test_video_probe_limits_and_duplicate(self):
        from unittest.mock import patch
        from media_assets.apify_probe import start
        with patch("media_assets.apify_probe.api", return_value={"data": {"id": "video"}}) as api:
            url = "https://www.instagram.com/reels/demo/"
            start("dummy", "reels", url, download=True)
            self.assertTrue(api.call_args.args[2]["includeDownloadedVideo"])
            self.assertIn("maxTotalChargeUsd=0.0236", api.call_args.args[1])
            with self.assertRaises(SpendBlocked):
                start("dummy", "reels", url, download=True)
            self.assertEqual(api.call_count, 1)

    def test_tiktok_download_fee(self):
        entry = reserve_search(uuid4(), "tiktok", 1, download=True)
        self.assertEqual(entry.estimate, Decimal("0.006"))
        self.assertEqual(entry.reserved, Decimal("0.50"))

    def test_reel_comparison(self):
        from unittest.mock import patch
        from media_assets.apify_probe import compare_reel, job_id
        job = job_id("reels")
        original = reserve_search(job, "reels", 1)
        original.provider_run = "original"
        original.save()
        reconcile(job, "failed", "0.0036")
        url = "https://www.instagram.com/reel/example/"
        responses = [{"data": {"id": "original", "defaultKeyValueStoreId": "store"}},
                     {"username": [url]}]
        with patch("media_assets.apify_probe.api") as api:
            api.side_effect = responses + [{"data": {"id": "comparison"}}] + responses
            compare_reel("dummy")
            self.assertEqual(api.call_args.args[2], dict(directUrls=[url], resultsType="reels", resultsLimit=1))
            self.assertIn("apify~instagram-scraper/runs?maxItems=1&maxTotalChargeUsd=0.0027", api.call_args.args[1])
            with self.assertRaises(SpendBlocked):
                compare_reel("dummy")

    @override_settings(DAILY_SPEND_USD="52", MONTHLY_SPEND_USD="52")
    def test_combined_campaign_survives_rollover(self):
        with self.settings(VALIDATION_START=(timezone.now() - timedelta(days=60)).isoformat()):
            entry = reserve_search(uuid4(), "tiktok", 50)
            SpendEntry.objects.filter(pk=entry.pk).update(provider="Kie.ai", actual=Decimal("49.51"), result="succeeded", reconciled_at=timezone.now(),
                created_at=timezone.now() - timedelta(days=40))
            with self.assertRaises(SpendBlocked):
                reserve_search(uuid4(), "tiktok", 50)

    @override_settings(APIFY_DAILY_USD="0")
    def test_apify_specific_zero_blocks_global_allowance(self):
        with self.assertRaises(SpendBlocked):
            reserve_search(uuid4(), "instagram", 1)
        self.assertFalse(SpendEntry.objects.exists())
