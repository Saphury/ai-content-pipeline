"""Bounded account searches. Submission and read-only polling are separate."""
from datetime import UTC, datetime, time, timedelta
from decimal import Decimal
import re
from uuid import NAMESPACE_URL, uuid5

from django.conf import settings
from django.core.cache import cache
from django.db import connection
from django.utils import timezone

from .apify_probe import api, _submit
from .models import SpendEntry
from .sourcing import RATES
from .spending import SpendBlocked, reconcile


def plan(platform, account, start, end, limit):
    today = timezone.localdate()
    if end > today or (start and start > end):
        raise SpendBlocked("Choose dates in order ending no later than today.")
    if platform == "instagram" and end < today:
        raise SpendBlocked("Choose a range ending today. Instagram cannot target an earlier end date efficiently.")
    if limit not in (50, 100, 200, 500, 1000) or platform not in ("instagram", "tiktok"):
        raise SpendBlocked("Unsupported account search.")
    if not re.fullmatch(r"[a-z0-9_.]{1,30}", account) or account in (".", ".."):
        raise SpendBlocked("Invalid account.")
    _, fee, rate = RATES[platform]
    def boundary(day):
        return datetime.combine(day, time.min, timezone.get_current_timezone()).astimezone(UTC)
    if platform == "instagram":
        body = dict(directUrls=[f"https://www.instagram.com/{account}/"], resultsType="posts",
                    resultsLimit=limit, addParentData=False)
        if start:
            body["onlyPostsNewerThan"] = boundary(start).strftime("%Y-%m-%dT%H:%M:%SZ")
    else:
        body = dict(profiles=[account], profileSorting="latest", profileScrapeSections=["videos"],
                    resultsPerPage=limit, excludePinnedPosts=True, shouldDownloadVideos=False,
                    shouldDownloadSlideshowImages=False, shouldDownloadCovers=False, scrapeRelatedVideos=False)
        if start:
            rate += 13
            body["oldestPostDateUnified"] = boundary(start).strftime("%Y-%m-%dT%H:%M:%SZ")
            if end < today:
                last = boundary(end + timedelta(days=1)) - timedelta(seconds=1)
                body["newestPostDate"] = last.strftime("%Y-%m-%dT%H:%M:%SZ")
    scope = f"pipeline/discovery/{platform}/{account}/{start}/{end}/{limit}"
    return uuid5(NAMESPACE_URL, scope), body, Decimal(fee + rate * limit) / 10000


def submit(token, platform, account, start, end, limit):
    if settings.PRODUCTION or not connection.get_autocommit():
        raise SpendBlocked("Development only. A committed reservation is required.")
    job, body, _ = plan(platform, account, start, end, limit)
    _submit(token, job, platform, body, False, limit=limit, dated=bool(start))
    return job


def results(token, job, limit, *, filtered=False):
    """Recover the same provider dataset after cache eviction, never resubmit."""
    key = f"account:{job}"
    saved = cache.get(key)
    if saved is not None:
        return saved
    entry = SpendEntry.objects.get(pk=job)
    if not entry.provider_run:
        raise SpendBlocked("Submission unconfirmed. Check Apify history before continuing.")
    run = api(token, "actor-runs/" + entry.provider_run)["data"]
    if run["id"] != entry.provider_run:
        raise SpendBlocked("Run mismatch.")
    status = run["status"]
    if status not in ("SUCCEEDED", "FAILED", "ABORTED", "TIMED-OUT"):
        return None
    ok = status == "SUCCEEDED"
    counts = run.get("chargedEventCounts")
    amount = run.get("usageTotalUsd")
    if entry.actual is None:
        if not amount or not counts or counts != run.get("accountedChargedEventCounts"):
            return None
        if ok and (not counts.get("result") or
                   (filtered and counts.get("filter-applied", 0) < counts["result"])):
            return None
        if not ok:
            entry = reconcile(job, "failed", amount)
    if not ok:
        raise SpendBlocked(f"Search failed. Recorded cost USD {entry.actual}. No automatic retry.")
    dataset = run["defaultDatasetId"]
    if not re.fullmatch("[a-zA-Z0-9]{1,64}", dataset):
        raise SpendBlocked("Invalid dataset.")
    rows = []
    while len(rows) < limit:
        size = min(20, limit - len(rows))
        page = api(token, f"datasets/{dataset}/items?clean=true&offset={len(rows)}&limit={size}")
        if not isinstance(page, list) or len(page) > size:
            raise SpendBlocked("Unexpected results.")
        rows.extend(page)
        if len(page) < size:
            break
    if entry.actual is None:
        if counts["result"] < len(rows):
            return None
        entry = reconcile(job, "succeeded", amount)
    saved = (rows, entry.actual)
    cache.set(key, saved, 900)
    return saved


def normalize(row, platform, account):
    """Extract only display fields from a matching post. Keep media URLs server-side."""
    tik = platform == "tiktok"
    if tik:
        if row["authorMeta"]["name"].lower() != account or row.get("isStory"):
            return
        code = str(row["id"])
        if not re.fullmatch("[0-9]+", code):
            return
        video = not row.get("isSlideshow")
        kind = "Video" if video else "Photo post"
        url = f"https://www.tiktok.com/@{account}/{'video' if video else 'photo'}/{code}"
        poster = (row.get("videoMeta") or {}).get("coverUrl")
        if not video and row.get("slideshowImageLinks"):
            poster = row["slideshowImageLinks"][0]["tiktokLink"]
        fields = ["playCount", "diggCount", "commentCount"]
    else:
        if row["ownerUsername"].lower() != account:
            return
        code = row["shortCode"]
        if not re.fullmatch("[A-Za-z0-9_-]+", code):
            return
        kind = {"Sidecar": "Carousel", "Video": "Reel", "Image": "Photo"}[row["type"]]
        video = kind == "Reel"
        url = f"https://www.instagram.com/{'reel' if video else 'p'}/{code}/"
        poster = row.get("displayUrl")
        fields = ["videoViewCount", "likesCount", "commentsCount"]
    stamp = datetime.fromisoformat(row["createTimeISO" if tik else "timestamp"])
    if stamp.tzinfo is None:
        return
    metrics = [row.get(name) for name in fields]
    views, likes, comments = [n if type(n) is int and n >= 0 else None for n in metrics]
    return dict(id=code, url=url, kind=kind, video=video, poster=poster, recent=stamp,
                views=views, likes=likes, comments=comments, raw=row)
