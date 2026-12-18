from django.conf import settings
from django.db import models
from django.db.models.functions import Lower, Trim


class Profile(models.Model):
    # The numeric primary key is the permanent identity behind the display code.
    id = models.BigAutoField(primary_key=True)
    name = models.CharField(max_length=100)
    active = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["id"]
        constraints = [
            models.CheckConstraint(condition=models.Q(id__gt=0) & ~models.Q(id=2),
                                   name="profile_reserve_m02"),
            models.UniqueConstraint(Lower(Trim("name")), name="profile_unique_name"),
        ]

    @property
    def code(self):
        return f"M{self.pk:02d}"


class ProfileChange(models.Model):
    profile = models.ForeignKey(Profile, on_delete=models.PROTECT, related_name="changes")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    name = models.CharField(max_length=100)
    active = models.BooleanField()
    recorded_at = models.DateTimeField(auto_now_add=True)


class Pose(models.TextChoices):
    UPPER = "upper", "Upper body"
    FACE = "face", "Face close-up"
    FULL = "full", "Full body"
    THREE_QUARTER = "three-quarter", "Three-quarter"
    SIDE = "side", "Side profile"
    SMILE = "smile", "Smile"


class ReferenceVersion(models.Model):
    profile = models.ForeignKey(Profile, on_delete=models.PROTECT, related_name="references")
    pose = models.CharField(max_length=16, choices=Pose)
    version = models.PositiveIntegerField()
    original = models.OneToOneField("media_assets.FileRecord", on_delete=models.PROTECT,
                                    related_name="reference")

    class Meta:
        ordering = ["-version"]
        constraints = [
            models.UniqueConstraint(fields=["profile", "pose", "version"], name="unique_pose_version"),
            models.CheckConstraint(condition=models.Q(pose__in=Pose.values, version__gt=0),
                                   name="valid_reference_version"),
        ]
