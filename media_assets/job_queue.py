"""Reviewed development jobs. No provider or spending path."""
import hashlib
import json

from django.conf import settings
from django.core import signing
from django.db import transaction
from django.utils import timezone

from .models import GenerationJob
from .storage import private_store, StorageError, LocalStore
from .generation_plan import dry_requests, media_slot
from profiles.models import ReferenceVersion


def verified_input(record):
    store = private_store()
    if not isinstance(store, LocalStore):
        return False
    try:
        data = store.read(record.object_key)
    except (StorageError, OSError):
        return False
    return len(data) == record.size_bytes and hashlib.sha256(data).hexdigest() == record.sha256


def fingerprint(snapshot):
    return hashlib.sha256(json.dumps(snapshot, sort_keys=True).encode()).hexdigest()


def snapshot_for(model, source, refs, form, engine):
    selected = form.cleaned_data["references"]
    references = [dict(id=r.pk, version=r.version, sha256=r.original.sha256)
                  for key, _, r in refs if key in selected]
    return dict(engine=engine, provider="Kie.ai", profile=model.pk, model_code=model.code,
                source=source.pk, sha256=source.original.sha256, references=references,
                inputs=dict(form.cleaned_data, references=[r["id"] for r in references]),
                estimate_usd=str(form.estimate()["usd"]))


def ticket(snapshot):
    return signing.TimestampSigner(salt="generation-dry-run").sign(fingerprint(snapshot))


@transaction.atomic
def enqueue(source, model, snapshot, signed):
    digest = fingerprint(snapshot)
    if settings.PRODUCTION or signing.TimestampSigner(salt="generation-dry-run").unsign(
            signed, max_age=900) != digest:
        raise signing.BadSignature
    return GenerationJob.objects.get_or_create(
        fingerprint=digest, defaults=dict(source=source, profile=model, snapshot=snapshot))


@transaction.atomic
def check_next():
    if settings.PRODUCTION:
        raise PermissionError
    job = GenerationJob.objects.select_for_update(skip_locked=True).filter(
        dry_run=True, status="queued").order_by("created_at").first()
    if job is None:
        return None
    data = job.snapshot
    source = job.source
    valid = (job.fingerprint == fingerprint(data) and job.profile.active
             and data["profile"] == job.profile_id and data["source"] == source.pk
             and source.route == "generate" and source.original.state == "ready"
             and source.original.sha256 == data["sha256"]
             and (data["inputs"]["source_role"] != "reference" or verified_input(source.original)))
    for ref in (data["references"] if valid else []):
        version = ReferenceVersion.objects.select_related("original").filter(
            pk=ref["id"], profile=job.profile, version=ref["version"], original__state="ready",
            original__owner_id=source.original.owner_id, original__sha256=ref["sha256"]).first()
        if (not version or not media_slot(version.original, data["engine"] == "Wan 3.0")
                or not verified_input(version.original)):
            valid = False
            break
    if valid:
        try:
            dry_requests(job)
        except (KeyError, TypeError, ValueError):
            valid = False
    job.status = "checked" if valid else "blocked"
    job.finished_at = timezone.now()
    job.save(update_fields=["status", "finished_at"])
    return job
