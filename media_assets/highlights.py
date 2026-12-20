"""Development-only, explicitly confirmed Highlight requests and private previews."""
import os
import re
import subprocess
from pathlib import Path
from uuid import NAMESPACE_URL, uuid4, uuid5

from django.conf import settings
from django.core import signing
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.db import DatabaseError, connection
from django.http import Http404
from django.shortcuts import redirect
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe

from .apify_probe import _submit, api
from .direct import download, instagram_media
from .images import InvalidImage
from .models import SpendEntry
from .sources import SourceForm, import_files
from .spending import HIGHLIGHT_ACTOR, SpendBlocked, highlight_price, reconcile, amount as usd
from .storage import StorageError
from .videos import inspect_video
from .views import video_response


def payload(account, group, limit):
    if group:
        return dict(highlightIds=[group], includeStories=True, includeActiveStories=False,
                    maxStoriesPerHighlight=limit, maxTotalItems=limit)
    return dict(usernames=[account], includeStories=False, includeActiveStories=False,
                maxHighlightsPerUser=limit, maxTotalItems=limit)


def scope(account, group):
    # Reopen existing small validation datasets without another paid request.
    limits = (100, 5, 4) if group else (25, 3)
    for limit in limits:
        body = payload(account, group, limit)
        job = uuid5(NAMESPACE_URL, "c5f/test/" + str(body))
        if limit == limits[0]:
            primary = (job, limit, body)
        if SpendEntry.objects.filter(pk=job, endpoint=HIGHLIGHT_ACTOR).exists():
            return job, limit, body
    return primary


def poll(token, entry, limit, group):
    key = f"highlights:{entry.pk}"
    saved = cache.get(key)
    if saved is not None:
        return saved
    if not entry.provider_run:
        raise SpendBlocked("Submission unconfirmed. Check Apify history before continuing.")
    run = api(token, "actor-runs/" + entry.provider_run)["data"]
    if run["id"] != entry.provider_run:
        raise ValueError
    if run["status"] not in ("SUCCEEDED", "FAILED", "TIMED-OUT", "ABORTED"):
        return None
    ok = run["status"] == "SUCCEEDED"
    rows = []
    if ok:
        dataset = run["defaultDatasetId"]
        if not re.fullmatch(r"[a-zA-Z0-9]{1,64}", dataset):
            raise ValueError
        rows = api(token, f"datasets/{dataset}/items?clean=true&limit={limit}")
        if not isinstance(rows, list) or len(rows) > limit:
            raise ValueError
    if entry.actual is None:
        counts = run.get("chargedEventCounts")
        event = "story-item" if group else "highlight-found"
        amount = run.get("usageTotalUsd")
        if (not amount or not counts or counts != run.get("accountedChargedEventCounts")
                or (ok and counts.get(event, 0) != len(rows))
                or (rows and usd(amount) <= usd("0.00005"))):
            return None
        entry = reconcile(entry.pk, "succeeded" if ok else "failed", amount)
    if not ok:
        raise SpendBlocked(f"Retrieval failed. Recorded USD {entry.actual}. No automatic retry.")
    cache.set(key, (rows, entry.actual), 900)
    return rows, entry.actual


def fetch(request, ctx, token, group=""):
    account = ctx["account"]
    job, limit, body = scope(account, group)
    feed = "highlight-items" if group else "highlight-list"
    price = highlight_price(feed, limit)
    identity = [request.user.pk, account, str(job), str(price)]
    entry = SpendEntry.objects.filter(pk=job, endpoint=HIGHLIGHT_ACTOR).first()
    if not entry:
        if request.POST.get("action") != "retrieve":
            ctx.update(quote=signing.dumps(identity, salt="highlights"), price=price, limit=limit)
            return
        if signing.loads(request.POST.get("quote", ""), salt="highlights", max_age=900) != identity:
            raise signing.BadSignature
        if settings.PRODUCTION or not connection.get_autocommit():
            raise SpendBlocked("A development budget reservation is required.")
        _submit(token, job, feed, body, False, limit=limit)
        entry = SpendEntry.objects.get(pk=job)
    result = poll(token, entry, limit, group)
    if result is None:
        ctx["waiting"] = True
        return
    rows, cost = result
    ctx.update(cost=cost, limit=limit, returned=len(rows))
    return rows


def preview_key(request, url, video=False):
    key = uuid4()
    if video:
        cache.set(f"highlight-video:{request.user.pk}:{key}", url, 900)
    else:
        cache.set(f"cover:{request.user.pk}:{key}", ("https://www.instagram.com/p/preview/", url), 900)
    return key


@never_cache
@require_safe
def video(request, key):
    if settings.PRODUCTION:
        raise Http404
    name = f"highlight-video:{request.user.pk}:{key}"
    link = cache.get(name)
    if not link:
        raise Http404
    try:
        data = cache.get(name + ":data")
        if data is None:
            upload, = download([(instagram_media(link), True)])
            data = inspect_video(upload)[0]
            cache.set(name + ":data", data, 60)
        return video_response(request, data)
    except (ValueError, InvalidImage, OSError, subprocess.SubprocessError):
        raise Http404 from None


def parse(rows, account, group):
    found = {}
    for row in rows:
        if row["ownerUsername"].lower() != account:
            raise ValueError
        hid = str(row["highlightId"])
        if not re.fullmatch("[0-9]{1,30}", hid):
            raise ValueError
        if not group:
            if row["recordType"] != "highlight" or hid in found:
                raise ValueError
            found[hid] = dict(key=hid, title=row.get("highlightTitle") or "Untitled",
                              poster=row.get("coverThumbnailUrl"))
            continue
        mid = str(row["mediaId"])
        url = f"https://www.instagram.com/stories/{account}/{mid}/"
        if (row["recordType"] != "story" or group != hid or mid in found
                or not re.fullmatch("[0-9]{1,30}", mid) or row["storyUrl"] != url):
            raise ValueError
        clip = {"image": False, "video": True}[row["mediaType"]]
        link = instagram_media(row["videoUrl" if clip else "imageUrl"])
        found[mid] = dict(key=mid, url=url, file=(link, clip), position=int(row["position"]),
                          poster=row.get("thumbnailUrl") or row.get("imageUrl"))
    return found


def live(request, ctx, *, direct_id=None):
    ctx["live"] = True
    try:
        path = os.environ.get("C5_TOKEN_FILE")
        if settings.PRODUCTION or not path or not (token := Path(path).read_text().strip()):
            raise SpendBlocked("Live retrieval is unavailable. Try samples or manual import.")
        if direct_id:
            group = direct_id
            ctx.update(account="", active=dict(key=group, title="Linked Highlight"))
        else:
            rows = fetch(request, ctx, token)
            if rows is None:
                return
            groups = parse(rows, ctx["account"], "")
            ctx.update(collections=groups.values(), listed=True, list_cost=ctx["cost"], list_limit=ctx["limit"])
            for item in groups.values():
                if item["poster"]:
                    item["cover"] = preview_key(request, item["poster"])
            group = request.POST.get("collection")
            if not group:
                return
            ctx["active"] = groups[group]
        rows = fetch(request, ctx, token, group)
        if rows is None:
            return
        if direct_id and rows:
            owner = rows[0]["ownerUsername"].lower()
            if not re.fullmatch(r"[a-z0-9_.]{1,30}", owner) or ".." in owner or owner.endswith("."):
                raise ValueError
            ctx["account"] = owner
            ctx["active"]["title"] = rows[0].get("highlightTitle") or "Linked Highlight"
        items = parse(rows, ctx["account"], group)
        ordered = sorted(items.values(), key=lambda i: i["position"])
        for item in ordered:
            if item["poster"]:
                item["cover"] = preview_key(request, item["poster"])
            if item["file"][1]:
                item["clip"] = preview_key(request, item["file"][0], True)
        importing = request.POST.get("action") == "import"
        destination = SourceForm(dict(profile=request.POST.get("profile"), route=request.POST.get("route"),
                                      platform="instagram") if importing else None)
        ctx.update(media=ordered, opened=True, destination=destination)
        if importing:
            ids = request.POST.getlist("selected")
            chosen = [item for item in ordered if item["key"] in ids]
            ctx["selected"] = ids
            if not 1 <= len(ids) <= 20 or len(ids) != len(chosen):
                raise InvalidImage("Select 1–20 different items from this collection.")
            if not destination.is_valid():
                raise InvalidImage("Choose an active model and next step.")
            files = download([i["file"] for i in chosen])
            import_files(request.user, files, destination, group_urls=[i["url"] for i in chosen])
            return redirect("sources")
    except (SpendBlocked, InvalidImage) as exc:
        ctx["problem"] = str(exc)
    except (ValidationError, KeyError, AttributeError, TypeError, ValueError, signing.BadSignature, OSError,
            DatabaseError, StorageError, subprocess.SubprocessError):
        ctx["problem"] = "Could not verify this request or media. Reopen the collection or use manual import."
