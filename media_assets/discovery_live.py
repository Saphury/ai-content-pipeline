"""Account discovery UI. Only signed confirmations can start a run."""
from datetime import UTC
from statistics import median
from collections import defaultdict
import subprocess
from uuid import uuid4

from django.core import signing
from django.core.cache import cache
from django.db import DatabaseError
from django.shortcuts import redirect
from django.utils import timezone

from . import apify_access
from .account_search import normalize, plan, results, submit
from .direct import LinkForm, assets, download, staged
from .images import InvalidImage
from .highlights import preview_key
from .live_links import retrieve_link
from .models import Source, SpendEntry
from .sources import SourceForm, import_files
from .spending import SpendBlocked
from .storage import StorageError


def result_rows(data, d, start, end):
    platform = d["platform"]
    found = {}
    for record in data:
        try:
            item = normalize(record, platform, d["account"])
        except (ValueError, TypeError, AttributeError, KeyError, IndexError):
            continue
        if not item:
            continue
        day = timezone.localdate(item["recent"])
        if (start and day < start) or day > end:
            continue
        if d["kind"] != "all" and item["video"] != (d["kind"] == "videos"):
            continue
        item["instant"] = item["recent"].astimezone(UTC)
        found[item["id"]] = item
    used = set()
    saved = set()
    for url, workflow in Source.objects.filter(platform=platform, cover=None).exclude(url="").values_list(
            "url", "uses__workflow_id"):
        link = LinkForm({"url": url})
        if not link.is_valid() or not link.cleaned_data["url"].startswith(f"https://www.{platform}.com/"):
            continue
        post = link.cleaned_data["url"].rstrip("/").split("/")[-1]
        saved.add(post)
        if workflow:
            used.add(post)
    for code, row in found.items():
        row.update(used=code in used, saved=code in saved)
    return sorted(found.values(), key=lambda row: row["instant"], reverse=True)[:d["limit"]]


def compare_sample(rows, metric):
    """Use the pre-display sample from one account. Never mix formats."""
    if metric not in {"views", "likes", "comments"}:
        return False
    groups = defaultdict(list)
    for row in rows:
        groups[row["kind"]].append(row)
    available = False
    for group in groups.values():
        values = [row[metric] for row in group if row[metric] is not None]
        if len(values) < 30 or len(values) * 5 < len(group) * 4:
            continue
        baseline = median(values)
        if baseline <= 0:
            continue
        for row in group:
            if row[metric] is not None:
                row["comparison"] = dict(metric=metric, count=len(values), baseline=baseline,
                                         multiple=row[metric] / baseline)
                available = True
    return available


def present(request, rows, platform):
    for row in rows:
        if isinstance(row["poster"], str) and row["poster"]:
            key = uuid4()
            cache.set(f"cover:{request.user.pk}:{key}", (row["url"], row["poster"]), 900)
            row["cover"] = key
        if platform == "tiktok" and row["video"]:
            continue
        if row["kind"] == "Carousel" and isinstance(row["raw"].get("childPosts"), list):
            count = len(row["raw"]["childPosts"])
            if count > 20:
                row["blocked"] = f"{count} slides exceed the 20-file limit. No slides were imported."
                continue
        try:
            row["files"] = assets(row["url"], row["raw"], "")
            row["slide_count"] = len(row["files"])
            if platform == "instagram" and len(row["files"]) == 1 and row["files"][0][1]:
                row["clip"] = preview_key(request, row["files"][0][0], video=True)
        except (ValueError, KeyError, TypeError, AttributeError, InvalidImage):
            row["blocked"] = "No complete media set within the 20-file limit. Use manual import."


def selection(request, ctx, rows, platform):
    ids = request.POST.getlist("selected")
    chosen = [row for row in rows if row["id"] in ids and not row.get("blocked") and not row["saved"]]
    if not chosen or len(chosen) != len(ids) or sum(len(r.get("files", [None])) for r in chosen) > 20:
        raise InvalidImage("Select distinct available posts with up to 20 files including slides.")
    destination = SourceForm(dict(profile=request.POST.get("profile"), route=request.POST.get("route"),
                                  platform=platform))
    ctx.update(destination=destination, selected=ids)
    if not destination.is_valid():
        raise InvalidImage("Choose an active model and next step.")
    groups = []
    for row in chosen:
        if "files" in row:
            groups.append(row["files"])
            continue
        # TikTok profile search returns metadata only. Request a single selected
        # clip using the exact same signed confirmation as Individual URL Import.
        state = {}
        item = staged(row["url"]) or retrieve_link(request, row["url"], state, allow_submit=request.POST.get("clip_url") == row["url"])
        if not item:
            ctx.update(clip=state, clip_url=row["url"])
            return
        groups.append(assets(row["url"], item["row"], item["store"]))
    uploads = download([f for group in groups for f in group])
    import_files(request.user, uploads, destination, group_sizes=list(map(len, groups)),
                 group_urls=[r["url"] for r in chosen])
    return redirect("sources")


def account(request, ctx, d, start, end, rank):
    ctx["live"] = True
    try:
        if not (token := apify_access.credential()):
            raise SpendBlocked("Live discovery is off in this environment.")
        platform = d["platform"]
        args = (platform, d["account"], start, end, d["limit"])
        job, _, price = plan(*args)
        identity = [request.user.pk, str(job), str(price)]
        ctx.update(price=price, tiktok=platform == "tiktok", account=d["account"])
        if not SpendEntry.objects.filter(pk=job).exists():
            if request.POST.get("action") != "search":
                ctx["confirm"] = signing.dumps(identity, salt="account")
                return
            if signing.loads(request.POST.get("confirm", ""), salt="account", max_age=900) != identity:
                raise signing.BadSignature
            submit(token, *args)
        outcome = results(token, job, d["limit"], filtered=platform == "tiktok" and bool(start))
        if outcome is None:
            ctx["waiting"] = True
            return
        data, cost = outcome
        eligible = result_rows(data, d, start, end)
        ctx["comparison"] = compare_sample(eligible, d["sort"])
        rows = rank(eligible, d["sort"], d["display"], d["hide_used"])
        present(request, rows, platform)
        ctx.update(posts=rows, returned=len(data), eligible=len(eligible), cost=cost, ready=True,
                   destination=SourceForm(), ticket=signing.dumps(identity, salt="selection"))
        if request.POST.get("action") in ("select", "retrieve"):
            if signing.loads(request.POST.get("ticket", ""), salt="selection", max_age=900) != identity:
                raise signing.BadSignature
            return selection(request, ctx, rows, platform)
    except signing.BadSignature:
        ctx["problem"] = "Review the search again. The confirmation expired or changed."
    except (SpendBlocked, InvalidImage) as exc:
        ctx["problem"] = str(exc)
    except (KeyError, ValueError, TypeError, OSError, subprocess.SubprocessError, StorageError, DatabaseError):
        ctx["problem"] = "Unable to verify the result. Check this search or your library before retrying."
