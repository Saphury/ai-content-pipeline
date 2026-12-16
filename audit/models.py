import uuid

from django.conf import settings
from django.db import models


class AuditEvent(models.Model):
    class Action(models.TextChoices):
        CHECK_SAVED = "check_saved", "Test record saved"
        UPLOADED = "uploaded", "Private image saved"
        FAILED = "failed", "Image upload failed"
        DOWNLOADED = "downloaded", "Original downloaded"
        LINK_ISSUED = "link_issued", "Temporary read authorized"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    file_record = models.ForeignKey(
        "media_assets.FileRecord", on_delete=models.PROTECT, related_name="events"
    )
    action = models.CharField(max_length=40, choices=Action)
    occurred_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["file_record"], condition=models.Q(action="check_saved"),
                name="one_creation_event_per_check",
            )
        ]
