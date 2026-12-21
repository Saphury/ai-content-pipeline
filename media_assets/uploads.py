from datetime import timedelta
import hashlib
import uuid

from django.core.exceptions import PermissionDenied
from django.db import DatabaseError, transaction
from django.http import Http404
from django.utils import timezone

from audit.models import AuditEvent
from .images import InvalidImage, inspect_upload
from .models import FileRecord
from .storage import KeyOccupied, R2Store, StorageError, private_store


def require_owner(owner):
    if not (owner.is_authenticated and owner.is_active and owner.is_owner):
        raise PermissionDenied


def ready_images(owner, *, profile_id=None, source=False):
    require_owner(owner)
    images = FileRecord.objects.filter(owner=owner, state=FileRecord.State.READY).order_by("-created_at")
    if source:
        return images.filter(source__isnull=False)
    images = images.filter(source__isnull=True)
    if profile_id is None:
        return images.filter(reference__isnull=True)
    return images.filter(reference__profile_id=profile_id)


def verified_bytes(store, record):
    data = store.read(record.object_key)
    if len(data) != record.size_bytes or hashlib.sha256(data).hexdigest() != record.sha256:
        raise StorageError
    return data


def log(record, action):
    AuditEvent.objects.create(actor=record.owner, file_record=record, action=action)


@transaction.atomic
def discard_pending(pk, store, *, occupied=False):
    # Recheck under lock. A committed upload must survive an ambiguous commit response.
    record = FileRecord.objects.select_for_update().filter(pk=pk, state="pending").first()
    if record:
        if not occupied:
            store.remove(record.object_key)
        record.state = FileRecord.State.FAILED
        record.save(update_fields=["state"])
        log(record, AuditEvent.Action.FAILED)


def cleanup_pending():
    cutoff = timezone.now() - timedelta(hours=1)
    store = private_store()
    ids = FileRecord.objects.filter(state="pending", created_at__lt=cutoff).values_list("pk", flat=True)
    for pk in ids.iterator():
        discard_pending(pk, store)


def upload_image(owner, upload, *, attach_record=None):
    require_owner(owner)
    data, name, mime, width, height = inspect_upload(upload, reference=attach_record is not None)
    return save_original(owner, data, name, mime, width, height, attach_record=attach_record)


def save_original(owner, data, name, mime, width, height, duration_ms=None, *, attach_record):
    require_owner(owner)
    store = private_store()
    record, created = reserve_original(owner, data, name, mime, width, height, duration_ms)
    if not created:
        if record.state == FileRecord.State.PENDING:
            raise StorageError
        if attach_record or hasattr(record, "reference") or hasattr(record, "source"):
            raise InvalidImage("This file is already saved. Choose a different original.")
        verified_bytes(store, record)
        return record
    commit_originals(store, [(record, data)], attach_record)
    record.refresh_from_db()
    return record


def reserve_original(owner, data, name, mime, width, height, duration_ms=None):
    require_owner(owner)
    digest = hashlib.sha256(data).hexdigest()
    # The partial unique constraint also covers two simultaneous submissions.
    return FileRecord.objects.filter(state__in=["pending", "ready"]).get_or_create(
        owner=owner, sha256=digest, defaults={
            "filename": name, "state": FileRecord.State.PENDING,
            "object_key": lambda: f"media/{uuid.uuid4().hex}", "size_bytes": len(data),
            "duration_ms": duration_ms, "content_type": mime, "width": width, "height": height,
        },
    )


def commit_originals(store, reserved, attach_record):
    attempted = set()
    try:
        with transaction.atomic():
            for pending, data in reserved:
                record = FileRecord.objects.select_for_update().get(pk=pending.pk, state="pending")
                if attach_record:
                    attach_record(record)
                attempted.add(record.pk)
                try:
                    store.put(record.object_key, data, record.content_type)
                except KeyOccupied:
                    attempted.remove(record.pk)
                    raise
                verified_bytes(store, record)
                record.state = FileRecord.State.READY
                record.save(update_fields=["state"])
                log(record, AuditEvent.Action.UPLOADED)
    except (InvalidImage, StorageError, DatabaseError):
        for pending, _ in reserved:
            discard_pending(pending.pk, store, occupied=pending.pk not in attempted)
        raise


def fetch_image(owner, pk, *, download=False, profile_id=None, source=False):
    record = ready_images(owner, profile_id=profile_id, source=source).filter(pk=pk).first()
    if not record:
        raise Http404
    data = verified_bytes(private_store(), record)
    if download:
        log(record, AuditEvent.Action.DOWNLOADED)
    return record, data


def provider_read_url(owner, pk):
    """Internal only. No public signing route or local-store fallback."""
    store = private_store()
    record = ready_images(owner).filter(pk=pk).first()
    if not record or not isinstance(store, R2Store):
        raise PermissionDenied
    verified_bytes(store, record)
    url = store.temporary_get(record.object_key)
    log(record, AuditEvent.Action.LINK_ISSUED)
    return url
