import uuid

from django.conf import settings
from django.db import models


class Draft(models.Model):
    """Immutable local preview. No external post ID or dispatch mechanism."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    profile = models.ForeignKey("profiles.Profile", on_delete=models.PROTECT)
    batch = models.ForeignKey("media_assets.MediaExport", on_delete=models.PROTECT)
    fingerprint = models.CharField(max_length=64, unique=True)
    kind = models.CharField(max_length=16)
    caption = models.TextField(blank=True, max_length=2200)
    disclosure = models.BooleanField()
    proposed_at = models.DateTimeField(null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class Caption(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    profile = models.ForeignKey("profiles.Profile", null=True, blank=True, on_delete=models.PROTECT)
    title = models.CharField(max_length=100)
    body = models.TextField(max_length=2200)
    version = models.PositiveIntegerField(default=1)
    archived = models.BooleanField(default=False)

    class Meta:
        ordering = ["title", "pk"]
        constraints = [
            models.UniqueConstraint(models.functions.Lower("title"), "owner", "profile",
                                    condition=models.Q(archived=False), nulls_distinct=False,
                                    name="active_caption_title_per_scope"),
        ]
