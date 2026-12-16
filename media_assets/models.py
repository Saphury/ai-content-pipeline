import uuid

from django.conf import settings
from django.db import models


class FileRecord(models.Model):
    """Metadata only. A persistence check never represents a stored media object."""

    class State(models.TextChoices):
        CHECK = "check", "Persistence check"
        PENDING = "pending", "Saving"
        READY = "ready", "Private"
        FAILED = "failed", "Upload failed"

    width = models.PositiveIntegerField(null=True)
    height = models.PositiveIntegerField(null=True)
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    state = models.CharField(max_length=24, choices=State)
    filename = models.CharField(max_length=255)
    object_key = models.CharField(max_length=255, unique=True, editable=False)
    content_type = models.CharField(max_length=100)
    size_bytes = models.PositiveBigIntegerField()
    sha256 = models.CharField(max_length=64)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["owner", "sha256"], condition=models.Q(state__in=["pending", "ready"]),
                name="one_active_original_per_owner",
            ),
            models.CheckConstraint(
                condition=models.Q(state="check") | (
                    models.Q(state__in=["pending", "ready", "failed"],
                             object_key__regex=r"^media/[0-9a-f]{32}$", size_bytes__gt=0,
                             content_type__in=["image/jpeg", "image/png"],
                             width__isnull=False, height__isnull=False, width__gt=0, height__gt=0)
                ), name="valid_media_metadata",
            ),
            models.UniqueConstraint(
                fields=["owner"], condition=models.Q(state="check"), name="one_check_per_owner"
            ),
            models.CheckConstraint(
                condition=models.Q(sha256__regex=r"^[0-9a-f]{64}$"), name="valid_file_sha256"
            ),
            models.CheckConstraint(
                condition=models.Q(object_key__regex=r"^[a-zA-Z0-9_-]+(/[a-zA-Z0-9_-]+)*$"),
                name="relative_storage_key",
            ),
        ]
