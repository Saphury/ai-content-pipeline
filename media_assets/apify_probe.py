"""Apify requests with explicit submission and read-only polling."""
import json
import re
from decimal import Decimal
from urllib.request import Request, HTTPRedirectHandler, build_opener
from uuid import NAMESPACE_URL, uuid5

from django.conf import settings
from django.db import connection

from . import apify_access
from .models import SpendEntry
from .sourcing import PlanForm
from .spending import SpendBlocked, reserve_search, reconcile


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def api(token, path, body=None):
    req = Request("https://api.apify.com/v2/" + path,
                  data=json.dumps(body).encode() if body else None,
                  headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"})
    with build_opener(NoRedirect).open(req, timeout=30) as response:
        return json.loads(response.read(2_000_000), parse_float=Decimal)


def payload(feed, url):
    form = PlanForm(dict(feed=feed, target=url, limit=10, sort="recent", window="all"))
    if not form.is_valid() or form.cleaned_data["limit"] != 1:
        raise SpendBlocked("One direct post required.")
    url = form.cleaned_data["target"]
    if feed == "instagram":
        return dict(directUrls=[url], resultsType="posts", resultsLimit=1)
    if feed == "reels":
        return dict(username=[url], resultsLimit=1, includeSharesCount=False,
                    includeTranscript=False, includeDownloadedVideo=False)
    return dict(postURLs=[url], resultsPerPage=1, shouldDownloadVideos=False,
                scrapeRelatedVideos=False)


def job_id(feed, retest=False, download=False):
    if download:
        if retest or feed not in ("reels", "tiktok"):
            raise SpendBlocked("Invalid video probe.")
        return uuid5(NAMESPACE_URL, "pipeline/c5e/video/" + feed)
    return uuid5(NAMESPACE_URL, "pipeline/c5e/single-post/" + feed + ("/retest" if retest else ""))


def compare_reel(token, *, second=False):
    """Compare the same failed direct input once using the general Instagram Actor."""
    if settings.PRODUCTION or not connection.get_autocommit():
        raise SpendBlocked("Requires standalone development execution.")
    original = job_id("reels", download=second)
    previous = SpendEntry.objects.get(job=original, result="failed", actual__isnull=False)
    run = api(token, "actor-runs/" + previous.provider_run)["data"]
    store = run["defaultKeyValueStoreId"]
    if run["id"] != previous.provider_run or not re.fullmatch("[a-zA-Z0-9]{1,64}", store):
        raise SpendBlocked("Unexpected run or storage.")
    url, = api(token, f"key-value-stores/{store}/records/INPUT")["username"]
    direct = payload("reels", url)["username"]
    body = dict(directUrls=direct, resultsType="reels", resultsLimit=1)
    _submit(token, uuid5(original, "general-reel"), "instagram", body, False)


def start(token, feed, url, *, retest=False, download=False):
    if settings.PRODUCTION or not connection.get_autocommit():
        raise SpendBlocked("Requires standalone development execution.")
    body = payload(feed, url)
    if retest and (feed not in ("reels", "tiktok") or not SpendEntry.objects.filter(
            job=job_id(feed), result="failed", actual__isnull=False).exists()):
        raise SpendBlocked("Retest requires a reconciled failure.")
    job = job_id(feed, retest, download)
    if download:
        body["includeDownloadedVideo" if feed == "reels" else "shouldDownloadVideos"] = True
    _submit(token, job, feed, body, download)


def _submit(token, job, feed, body, download, *, limit=1, dated=False):
    if apify_access.disabled() or not connection.get_autocommit():
        raise SpendBlocked("Sourcing disabled.")
    entry = reserve_search(job, feed, limit, download=download, dated=dated)
    path = f'acts/{entry.endpoint.replace("/", "~")}/runs?maxItems={limit}&maxTotalChargeUsd={entry.reserved}&timeout=90'
    try:
        run = api(token, path, body)["data"]["id"]
        if not re.fullmatch("[a-zA-Z0-9]{1,64}", run):
            raise ValueError
        SpendEntry.objects.filter(job=job).update(provider_run=run)
    except Exception:
        reconcile(job, "unknown")
        raise SpendBlocked("Submission unconfirmed. Do not retry.") from None


def check(token, feed, *, retest=False, download=False):
    if settings.PRODUCTION:
        raise SpendBlocked("Development only.")
    return poll(token, job_id(feed, retest, download), feed)


def poll(token, job, feed, *, details=None):
    if apify_access.disabled():
        raise SpendBlocked("Development only.")
    entry = SpendEntry.objects.get(job=job)
    if not entry.provider_run:
        raise SpendBlocked("Check provider history manually.")
    run = api(token, "actor-runs/" + entry.provider_run)["data"]
    if run["id"] != entry.provider_run:
        raise SpendBlocked("Run mismatch.")
    status = run["status"]
    if status not in ("SUCCEEDED", "FAILED", "ABORTED", "TIMED-OUT"):
        return "pending", None, []
    rows = []
    if status == "SUCCEEDED":
        if details is not None and feed == "tiktok":
            details["store"] = run.get("defaultKeyValueStoreId", "")
        dataset = run["defaultDatasetId"]
        if not re.fullmatch("[a-zA-Z0-9]{1,64}", dataset):
            raise SpendBlocked("Invalid dataset identifier.")
        rows = api(token, f"datasets/{dataset}/items?limit=1&clean=true")
    if details is not None and isinstance(rows, list) and rows and isinstance(rows[0], dict):
        if rows[0].get("error") == "restricted_page":
            details["restricted"] = True
            details["age"] = "age-restrict" in str(rows[0].get("errorDescription", "")).lower()
    if not (isinstance(rows, list) and len(rows) == 1 and isinstance(rows[0], dict)
            and rows[0].get("id") and not rows[0].get("error")):
        rows = []
    result = "succeeded" if rows else "failed"
    billed = run.get("usageTotalUsd")
    # A terminal run can still show a provisional zero or only the start fee.
    counts = run.get("chargedEventCounts")
    if not billed or not counts or counts != run.get("accountedChargedEventCounts"):
        billed = None
    elif status == "SUCCEEDED" and not counts.get("reel" if feed == "reels" else "result"):
        billed = None
    elif (feed == "tiktok" and rows and rows[0].get("mediaUrls") and not rows[0].get("isSlideshow")
          and not counts.get("video-download")):
        # A result and start fee can both settle before the staged video download.
        billed = None
    if entry.actual is None:
        entry = reconcile(entry.job, result, billed)
    return result, entry.actual, rows
