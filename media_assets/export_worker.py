"""Process one owner-approved batch at a time, using the configured private store."""
from hashlib import sha256
from uuid import uuid5
from struct import error as StructError

from django.conf import settings
from django.db import transaction
from django.http import Http404
from django.utils import timezone

from .export_views import approved, digest
from .image_export import ExportBlocked, process_image, INVALID
from .models import MediaExport
from .video_export import process_video
from .storage import KeyOccupied, LocalStore, R2Store, StorageError, private_store


def process_batch(batch, store):
    kind = "direct" if batch.direct_id else "candidate"
    pk = batch.direct_id or batch.candidate_id
    options = dict(ratio=batch.ratio, framing=batch.framing)
    _, assets = approved(batch.owner, kind, pk)
    if digest(batch.owner, kind, pk, assets, options) != batch.fingerprint:
        raise Http404
    files = []
    for index, asset in enumerate(assets, 1):
        original = asset.object_key if batch.direct_id else "media/" + asset.pk.hex
        data = store.read(original)
        if sha256(data).hexdigest() != asset.sha256:
            raise StorageError
        if asset.content_type == "video/mp4":
            result, info = process_video(data, batch.ratio, batch.framing)
        else:
            result, info = process_image(data, batch.ratio, batch.framing)
        key = "media/" + uuid5(batch.pk, str(index)).hex
        try:
            store.put(key, result, info["mime"])
        except KeyOccupied:
            # A stopped worker may already have completed this exact private copy.
            pass
        if store.read(key) != result:
            raise StorageError
        files.append(dict(info, key=key, size=len(result), sha256=sha256(result).hexdigest(),
                          original=str(asset.pk), original_sha256=asset.sha256))
    # Recheck after rendering. Never expose part of a collection.
    _, current = approved(batch.owner, kind, pk, lock=True)
    if digest(batch.owner, kind, pk, current, options) != batch.fingerprint:
        raise Http404
    return files


@transaction.atomic
def run_next():
    if (settings.PRODUCTION and not settings.SOFT_LAUNCH):
        raise PermissionError
    store = private_store()
    if not isinstance(store, R2Store if settings.PRODUCTION else LocalStore):
        raise PermissionError
    batch = MediaExport.objects.filter(status="queued").select_for_update(
        skip_locked=True).order_by("created_at").first()
    if batch is None:
        return None
    try:
        batch.files = process_batch(batch, store)
    except Http404:
        batch.status, batch.reason = "canceled", "Approval changed. Review the collection again."
    except ExportBlocked as exc:
        batch.status, batch.reason = "blocked", str(exc)
    except StorageError:
        batch.status, batch.reason = "failed", "Private file verification failed."
    except (OSError, ValueError, SyntaxError, OverflowError, StructError, TypeError):
        batch.status, batch.reason = "failed", INVALID
    else:
        batch.status = "ready"
    batch.finished_at = timezone.now()
    if batch.status == "failed":
        batch.failures.append({"at": batch.finished_at.isoformat(), "reason": batch.reason})
    batch.save(update_fields=["status", "reason", "files", "finished_at", "failures"])
    return batch
