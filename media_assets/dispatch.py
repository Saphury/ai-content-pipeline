"""Development generation. Only a signed owner review can reserve a batch."""
import base64
import hashlib
import json
import re
from datetime import timedelta
from decimal import Decimal
from io import BytesIO
from urllib.parse import urlsplit
from urllib.request import Request, build_opener

from PIL import Image
from django.conf import settings
from django.core import signing
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import transaction
from django.utils import timezone

from profiles.models import ReferenceVersion
from .apify_probe import NoRedirect
from .generation_plan import candidate_plan, media_slot
from .job_queue import fingerprint
from .kie_development import development_key
from .models import GenerationJob, GenerationOutput, Source, SourceUse, SpendEntry
from .spending import SpendBlocked, check_budget, reconcile
from .storage import KeyOccupied, LocalStore, R2Store, private_store, MAX_VIDEO_BYTES
from .videos import inspect_video


def enabled():
    return ((not settings.PRODUCTION or settings.SOFT_LAUNCH) and settings.KIE_GENERATION_ENABLED
            and isinstance(private_store(), R2Store if settings.PRODUCTION else LocalStore))


def signer(parent=None):
    # Bind review to its origin without giving an unchanged job a new paid identity.
    suffix = f":{parent.pk}" if parent is not None else ""
    return signing.TimestampSigner(salt="owner-generation-live" + suffix)


def identity(snapshot):
    return fingerprint({"live": snapshot})


@transaction.atomic
def reserve(source, model, snapshot, token, parent=None):
    digest = identity(snapshot)
    if not enabled() or signer(parent).unsign(token, max_age=900) != digest:
        raise signing.BadSignature
    job, created = GenerationJob.objects.get_or_create(
        fingerprint=digest, defaults=dict(source=source, profile=model, snapshot=snapshot, dry_run=False, parent_output=parent))
    if created:
        plan = candidate_plan(job)
        unit = Decimal(snapshot["estimate_usd"]) / len(plan)
        for key, payload in plan:
            check_budget(key, unit, provider="Kie.ai",
                         limits=(settings.KIE_DAILY_USD, settings.KIE_MONTHLY_USD))
            SpendEntry.objects.create(job=key, provider="Kie.ai", endpoint="createTask",
                                      model_name=payload["model"], estimate=unit, reserved=unit)
    return job, created


def api(route, body=None):
    upload = route == "upload"
    url = ("https://kieai.redpandaai.co/api/file-base64-upload" if upload
           else "https://api.kie.ai/api/v1/" + route)
    req = Request(url, data=json.dumps(body).encode() if body else None,
                  headers={"Authorization": "Bearer " + (settings.KIE_API_KEY if settings.PRODUCTION else development_key()), "Content-Type": "application/json"})
    with build_opener(NoRedirect).open(req, timeout=60) as response:
        result = json.loads(response.read(262144), parse_float=Decimal)
    if not upload and result.get("code") != 200:
        raise ValueError
    return result["data"]


def prepare(job, body):
    snapshot = job.snapshot
    source = job.source
    video = snapshot["engine"] == "Wan 3.0"
    if (not job.profile.active or source.route != "generate" or source.original.state != "ready"
            or source.original.sha256 != snapshot["sha256"] or source.pk != snapshot["source"]
            or job.profile_id != snapshot["profile"] or not source.original.owner.is_owner
            or not source.original.owner.is_active):
        raise ValueError
    records = {}
    for ref in snapshot["references"]:
        version = ReferenceVersion.objects.get(pk=ref["id"], profile=job.profile, version=ref["version"],
            original__owner=source.original.owner, original__sha256=ref["sha256"], original__state="ready")
        records[f"https://offline.invalid/master/{version.pk}"] = version.original
    records["https://offline.invalid/source.mp4" if source.original.duration_ms
            else "https://offline.invalid/source-image"] = source.original
    for field in ("image_input", "reference_image_urls", "reference_video_urls"):
        if field not in body:
            continue
        urls = []
        for slot in body[field]:
            record = records[slot]
            data = private_store().read(record.object_key)
            if (not media_slot(record, video) or len(data) != record.size_bytes
                    or hashlib.sha256(data).hexdigest() != record.sha256):
                raise ValueError
            encoded = base64.b64encode(data).decode("ascii")
            result = api("upload", {"uploadPath": "generation/inputs",
                                    "base64Data": f"data:{record.content_type};base64,{encoded}"})
            url = result["downloadUrl"]
            parsed = urlsplit(url)
            if parsed.scheme != "https" or parsed.netloc not in {"tempfile.redpandaai.co", "tempfile.aiquickdraw.com"}:
                raise ValueError
            urls.append(url)
        body[field] = urls


def download(url):
    parsed = urlsplit(url)
    if parsed.scheme != "https" or parsed.netloc != "tempfile.aiquickdraw.com":
        raise ValueError
    with build_opener(NoRedirect).open(url, timeout=60) as response:
        data = response.read(MAX_VIDEO_BYTES + 1)
    if not 0 < len(data) <= MAX_VIDEO_BYTES:
        raise ValueError
    return data


def save_output(job, entry, data):
    ms = None
    if job.snapshot["engine"] == "Wan 3.0":
        mime = "video/mp4"
        _, _, _, w, h, ms = inspect_video(SimpleUploadedFile("output.mp4", data, mime))
    else:
        with Image.open(BytesIO(data), formats=["JPEG", "PNG"]) as image:
            w, h = image.size
            if max(w, h) > 8192 or w*h > 25000000 or getattr(image, "is_animated", False):
                raise ValueError
            image.load()
            mime = Image.MIME[image.format]
    store = private_store()
    key = "media/" + entry.pk.hex
    try:
        store.put(key, data, mime)
    except KeyOccupied:
        pass
    if store.read(key) != data:
        raise ValueError
    with transaction.atomic():
        root = Source.objects.select_for_update().get(pk=job.source.cover_id or job.source_id)
        owner = job.source.original.owner
        GenerationOutput.objects.get_or_create(spend=entry, generation=job, owner=owner,
            sha256=hashlib.sha256(data).hexdigest(), defaults=dict(content_type=mime, width=w,
            height=h, duration_ms=ms, byte_size=len(data), prompt=job.snapshot["inputs"]["prompt"]))
        last = root.uses.order_by("-sequence").first()
        root.uses.get_or_create(workflow_id=job.pk, defaults=dict(actor=owner, profile=job.profile,
            phase="generate", model_name=job.profile.name, sequence=last.sequence+1 if last else 1))


def advance(job):
    """Claim before network I/O. Unknown submissions require reconciliation."""
    if not enabled() or job.dry_run or identity(job.snapshot) != job.fingerprint:
        raise PermissionError
    plan = candidate_plan(job)
    prepared = None
    states = []
    for key, payload in plan:
        entry = SpendEntry.objects.get(pk=key, model_name=payload["model"], provider="Kie.ai")
        if GenerationOutput.objects.filter(spend=entry).exists():
            states.append("complete")
            continue
        if entry.result == "failed":
            states.append("failed")
            continue
        if not entry.provider_run:
            if entry.result != "pending" or "uncertain" in states:
                states.append("uncertain")
                continue
            if prepared is None:
                try:
                    prepare(job, payload["input"])
                    prepared = payload
                except Exception:
                    for remaining, _ in plan:
                        if SpendEntry.objects.filter(pk=remaining, result="pending", provider_run=None).exists():
                            reconcile(remaining, "failed", 0)
                    return finish(job, "blocked")
            if not SpendEntry.objects.filter(pk=key, result="pending", provider_run=None).update(result="unknown"):
                states.append("uncertain")
                continue
            try:
                task = api("jobs/createTask", prepared)["taskId"]
                if not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", task):
                    raise ValueError
                entry.provider_run = task
                entry.result = "pending"
                entry.save(update_fields=["provider_run", "result"])
            except Exception:
                states.append("uncertain")
                continue
            states.append("running")
            continue
        try:
            info = api("jobs/recordInfo?taskId=" + entry.provider_run)
            if info["taskId"] != entry.provider_run or info["model"] != entry.model_name:
                raise ValueError
            state = info["state"]
            if state in ("waiting", "queuing", "generating"):
                states.append("running")
                continue
            if state not in ("success", "fail"):
                raise ValueError
            credits = info.get("creditsConsumed")
            reconcile(key, "failed" if state == "fail" else "succeeded",
                      Decimal(str(credits)) * Decimal(".005") if credits is not None else None)
            if state == "fail":
                states.append("failed")
                continue
            url, = json.loads(info["resultJson"])["resultUrls"]
            save_output(job, entry, download(url))
            states.append("complete")
        except Exception:
            states.append("retry_read")
    status = next((s for s in ("running", "retry_read", "uncertain") if s in states),
                  states[0] if len(set(states)) == 1 else "partial")
    return finish(job, status)


def finish(job, status):
    if status in ("retry_read", "running") and timezone.now() - job.created_at > timedelta(hours=2):
        status = "needs_review"
    job.reason = {
        "blocked": "Input verification or upload failed before submission.",
        "uncertain": "Task receipt unconfirmed. Reconcile provider history before retrying.",
        "failed": "Provider reported generation failure.",
        "partial": "Some candidates failed at the provider.",
        "retry_read": "Status or delivery unavailable. Checking again without resubmission.",
        "needs_review": "Polling paused after two hours. Reconcile the original provider tasks.",
    }.get(status, "")
    job.status = status
    job.finished_at = None if status in ("running", "retry_read") else timezone.now()
    job.save(update_fields=["status", "finished_at", "reason"])
    return status
