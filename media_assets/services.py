import hashlib
import uuid

from django.core.exceptions import PermissionDenied
from django.db import transaction

from audit.models import AuditEvent
from .models import FileRecord


@transaction.atomic
def save_check(owner):
    """Repeated requests return the original record without changing its timestamp."""
    if not (owner.is_authenticated and owner.is_active and owner.is_owner):
        raise PermissionDenied

    sample = b"AI Content Pipeline - persistence check\n"
    record, created = FileRecord.objects.get_or_create(
        owner=owner,
        state=FileRecord.State.CHECK,
        defaults={
            "filename": "persistence-check.txt",
            "object_key": lambda: f"checks/{uuid.uuid4().hex}",
            "content_type": "text/plain",
            "size_bytes": len(sample),
            "sha256": hashlib.sha256(sample).hexdigest(),
        },
    )
    if created:
        AuditEvent.objects.create(
            actor=owner, file_record=record, action=AuditEvent.Action.CHECK_SAVED
        )
    return record


def owner_check(owner):
    # Only show a successful check if its corresponding audit event exists.
    return AuditEvent.objects.select_related("file_record", "actor").filter(
        actor=owner, action=AuditEvent.Action.CHECK_SAVED, file_record__owner=owner,
        file_record__state=FileRecord.State.CHECK,
    ).first()
