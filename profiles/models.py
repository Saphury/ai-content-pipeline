from django.conf import settings
from django.db import models
from django.db.models.functions import Lower, Trim


class Profile(models.Model):
    # The numeric primary key is the permanent identity behind the display code.
    id = models.BigAutoField(primary_key=True)
    name = models.CharField(max_length=100)
    active = models.BooleanField(default=True)
    preferred_poses = models.JSONField(default=list, blank=True)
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


def reference_choices(profile, owner):
    ready = set(profile.references.filter(original__owner=owner, original__state="ready")
                .values_list("pose", flat=True))
    return [(p.value, p.label) for p in Pose if p in ready] + [
        (key, key.removeprefix("extra:")) for key in sorted(ready) if key.startswith("extra:")
    ]


class ReferenceVersion(models.Model):
    profile = models.ForeignKey(Profile, on_delete=models.PROTECT, related_name="references")
    pose = models.CharField(max_length=54)
    version = models.PositiveIntegerField()
    original = models.OneToOneField("media_assets.FileRecord", on_delete=models.PROTECT,
                                    related_name="reference")

    class Meta:
        ordering = ["-version"]
        constraints = [
            models.UniqueConstraint(fields=["profile", "pose", "version"], name="unique_pose_version"),
            models.CheckConstraint(condition=models.Q(version__gt=0) & (
                models.Q(pose__in=Pose.values) | models.Q(pose__regex=r"^extra:.+")),
                                   name="valid_reference_version"),
        ]


class ArchivedText(models.Model):
    """Pre-revision B3 data retained for database recovery only."""

    profile = models.ForeignKey(Profile, on_delete=models.PROTECT, related_name="+")
    kind = models.CharField(max_length=10)
    title = models.CharField(max_length=100)
    body = models.TextField(max_length=10000)
    preferred = models.BooleanField(default=False)

    class Meta:
        db_table = "profiles_savedtext"
        constraints = [
            models.UniqueConstraint("profile", "kind", Lower("title"), name="unique_model_text"),
            models.UniqueConstraint(fields=["profile", "kind"], condition=models.Q(preferred=True),
                                    name="one_default_per_kind"),
        ]


class InstagramDraft(models.Model):
    profile = models.OneToOneField(Profile, on_delete=models.PROTECT)
    zernio_profile = models.CharField(max_length=128)
    account = models.CharField(max_length=128)

    class Meta:
        constraints = [
            models.UniqueConstraint(Lower("zernio_profile"), name="unique_zernio_profile"),
            models.UniqueConstraint(Lower("account"), name="unique_instagram_account"),
        ]


class SettingsEvent(models.Model):
    profile = models.ForeignKey(Profile, on_delete=models.PROTECT, related_name="settings_events")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    action = models.CharField(max_length=80)
    recorded_at = models.DateTimeField(auto_now_add=True)


class ReferenceProfile(models.Model):
    profiles = models.ManyToManyField(Profile, related_name="reference_profiles", blank=True)
    platform = models.CharField(max_length=9, choices=[("instagram", "Instagram"), ("tiktok", "TikTok")])
    username = models.CharField(max_length=30)

    class Meta:
        ordering = ["platform", "username"]
        constraints = [
            models.UniqueConstraint(fields=["platform", "username"], name="unique_saved_account"),
            models.CheckConstraint(
                condition=models.Q(platform__in=["instagram", "tiktok"], username=Lower(Trim("username")))
                & ~models.Q(username__startswith="@") & ~models.Q(username=""),
                name="canonical_saved_account",
            ),
        ]

    @property
    def url(self):
        if self.platform == "instagram":
            return f"https://www.instagram.com/{self.username}/"
        return f"https://www.tiktok.com/@{self.username}"


class UploadProfile(models.Model):
    """Unverified Upload-Post mapping. Legacy InstagramDraft IDs are unrelated."""
    profile = models.OneToOneField(Profile, on_delete=models.PROTECT)
    creator = models.CharField(max_length=128)
    instagram = models.CharField(max_length=128, blank=True)
    tiktok = models.CharField(max_length=128, blank=True)
    facebook = models.CharField(max_length=128, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(Lower(field), condition=~models.Q(**{field: ""}),
                                    name=f"unique_upload_{field}")
            for field in ("creator", "instagram", "tiktok", "facebook")
        ]
