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

    duration_ms = models.PositiveIntegerField(null=True)

    @property
    def duration_seconds(self):
        return (self.duration_ms or 0) / 1000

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
                             content_type__in=["image/jpeg", "image/png", "video/mp4"],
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


class Source(models.Model):
    class Route(models.TextChoices):
        GENERATE = "generate", "Generation"
        REVIEW = "review", "Direct review"

    original = models.OneToOneField(FileRecord, on_delete=models.PROTECT, related_name="source")
    profile = models.ForeignKey("profiles.Profile", on_delete=models.PROTECT)
    platform = models.CharField(max_length=16, choices=[
        ("manual", "Manual"), ("instagram", "Instagram"), ("tiktok", "TikTok"), ("other", "Other")])
    url = models.URLField(max_length=500, blank=True)
    attribution = models.CharField(max_length=240, blank=True)
    route = models.CharField(max_length=12, choices=Route)

    @property
    def successes(self):
        return [event for event in self.uses.all() if event.workflow_id]

    # The first slide remains a normal source and anchors the other slides.
    cover = models.ForeignKey("self", null=True, on_delete=models.PROTECT, related_name="slides")
    position = models.PositiveSmallIntegerField(default=1)
    collection_size = models.PositiveSmallIntegerField(default=1)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["cover", "position"], name="unique_slide_position"),
            models.CheckConstraint(condition=(
                models.Q(cover__isnull=True, position=1) |
                models.Q(cover__isnull=False, position__range=(2, 20))
            ), name="valid_slide_position"),
        ]


class SourceUse(models.Model):
    """One historical or successful workflow entry for a single source or its entire ordered set."""

    source = models.ForeignKey(Source, on_delete=models.PROTECT, related_name="uses")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    profile = models.ForeignKey("profiles.Profile", on_delete=models.PROTECT)
    model_name = models.CharField(max_length=100)
    phase = models.CharField(max_length=12, choices=Source.Route)
    recorded_at = models.DateTimeField(auto_now_add=True)
    sequence = models.PositiveIntegerField()
    # Null identifies historical manual entries. D/E supply stable operation IDs.
    workflow_id = models.UUIDField(null=True, editable=False)
    acknowledged = models.BooleanField(null=True, editable=False)

    class Meta:
        ordering = ["-sequence"]
        constraints = [
            models.UniqueConstraint(fields=["source", "sequence"], name="unique_source_use"),
            models.UniqueConstraint(fields=["source", "workflow_id"], name="unique_source_workflow"),
            models.CheckConstraint(condition=models.Q(sequence__gt=0), name="positive_source_sequence"),
        ]


class SpendEntry(models.Model):
    """One reservation per job. A missing bill keeps the reservation open."""

    job = models.UUIDField(primary_key=True)
    provider_run = models.CharField(max_length=64, null=True, unique=True)
    provider = models.CharField(max_length=60)
    endpoint = models.CharField(max_length=120)
    model_name = models.CharField(max_length=120, blank=True)
    currency = models.CharField(max_length=3, default="USD")
    estimate = models.DecimalField(max_digits=16, decimal_places=6)
    reserved = models.DecimalField(max_digits=16, decimal_places=6)
    actual = models.DecimalField(max_digits=16, decimal_places=6, null=True)
    result = models.CharField(max_length=16, default="pending")
    created_at = models.DateTimeField(auto_now_add=True)
    reconciled_at = models.DateTimeField(null=True)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=models.Q(estimate__gt=0, reserved__gte=models.F("estimate")),
                                   name="covered_estimate"),
            models.CheckConstraint(condition=(
                models.Q(actual__isnull=True, reconciled_at__isnull=True) |
                models.Q(actual__isnull=False, actual__gte=0, reconciled_at__isnull=False)
            ), name="consistent_bill"),
        ]


class SourceAnalysis(models.Model):
    """Completed observations only. Original identifies the owner and unique active fingerprint."""
    original = models.ForeignKey(FileRecord, on_delete=models.CASCADE)
    configuration = models.CharField(max_length=120)
    observations = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["original", "configuration"],
                                               name="one_analysis_per_original_config")]


class GenerationJob(models.Model):
    """Immutable reviewed inputs. Dry runs cannot enter the paid worker."""
    reason = models.CharField(max_length=160, blank=True)
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    source = models.ForeignKey(Source, on_delete=models.PROTECT)
    profile = models.ForeignKey("profiles.Profile", on_delete=models.PROTECT)
    fingerprint = models.CharField(max_length=64, unique=True)
    snapshot = models.JSONField()
    parent_output = models.ForeignKey("GenerationOutput", null=True, on_delete=models.PROTECT,
                                      related_name="variations")
    dry_run = models.BooleanField(default=True)
    status = models.CharField(max_length=16, default="queued")
    created_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True)


    @property
    def elapsed_seconds(self):
        if self.finished_at:
            return round((self.finished_at - self.created_at).total_seconds())


class GenerationOutput(models.Model):
    """One private original per billed candidate. Trials have no source job."""
    spend = models.OneToOneField(SpendEntry, primary_key=True, on_delete=models.PROTECT)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    generation = models.ForeignKey(GenerationJob, null=True, on_delete=models.PROTECT)
    prompt = models.TextField()
    sha256 = models.CharField(max_length=64)
    content_type = models.CharField(max_length=32)
    width = models.PositiveIntegerField()
    height = models.PositiveIntegerField()
    duration_ms = models.PositiveIntegerField(null=True)
    byte_size = models.PositiveBigIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)


class CandidateReview(models.Model):
    """Append-only owner decisions. Technical job status stays independent."""
    class Decision(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"

    output = models.ForeignKey(GenerationOutput, related_name="reviews", on_delete=models.PROTECT)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    decision = models.CharField(max_length=12, choices=Decision)
    recorded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-id"]
        constraints = [
            models.CheckConstraint(condition=models.Q(decision__in=["pending", "approved", "rejected"]),
                                   name="valid_candidate_decision")
        ]


class DirectReview(models.Model):
    """One owner decision for the complete ordered original set."""
    source = models.ForeignKey(Source, on_delete=models.PROTECT, related_name="decisions")
    profile = models.ForeignKey("profiles.Profile", on_delete=models.PROTECT)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    decision = models.CharField(max_length=12, choices=CandidateReview.Decision)
    manifest = models.JSONField()
    recorded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-id"]
        constraints = [
            models.CheckConstraint(condition=models.Q(decision__in=["approved", "pending", "rejected"]),
                                   name="valid_direct_decision")
        ]


class MediaExport(models.Model):
    """A batch of derivatives bound to one immutable owner approval."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    direct = models.ForeignKey(DirectReview, null=True, on_delete=models.PROTECT)
    candidate = models.ForeignKey(CandidateReview, null=True, on_delete=models.PROTECT)
    ratio = models.CharField(max_length=10)
    framing = models.CharField(max_length=8)
    fingerprint = models.CharField(max_length=64, unique=True)
    status = models.CharField(max_length=16, default="queued")
    reason = models.CharField(max_length=180, blank=True)
    files = models.JSONField(default=list)
    failures = models.JSONField(default=list)
    created_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(condition=(
                models.Q(direct__isnull=False, candidate__isnull=True) |
                models.Q(direct__isnull=True, candidate__isnull=False)
            ), name="export_one_approval")
        ]
