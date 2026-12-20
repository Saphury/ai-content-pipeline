"""Local planning only. Never upload files or create provider posts."""
from datetime import datetime, timezone
from math import isfinite
from zoneinfo import ZoneInfo

EASTERN = ZoneInfo("America/New_York")
FORMATS = {"photo": "Photo", "carousel": "Carousel", "reel": "Reel",
           "trial": "Trial Reel", "story": "Story"}


class NotReady(ValueError):
    pass


def future_instant(wall, now):
    """Accept one unambiguous local wall time and compare exact instants."""
    if wall.tzinfo is not None or now.utcoffset() is None:
        raise NotReady("Choose a local Eastern time.")
    choices = set()
    for fold in (0, 1):
        instant = wall.replace(tzinfo=EASTERN, fold=fold).astimezone(timezone.utc)
        if instant.astimezone(EASTERN).replace(tzinfo=None) == wall:
            choices.add(instant)
    if len(choices) != 1:
        raise NotReady("This time is skipped or repeated by daylight saving. Choose another time.")
    instant = choices.pop()
    if instant <= now:
        raise NotReady("Choose a future time. Past times may publish immediately.")
    return instant


def checked_account(mapping, account, now):
    """A saved model mapping must match an independently retrieved destination."""
    if (not mapping or not mapping.profile.active or not mapping.zernio_profile or not mapping.account
            or account.get("profileId") != mapping.zernio_profile or account.get("id") != mapping.account
            or account.get("platform") != "instagram" or account.get("status") != "connected"
            or account.get("platformStatus") != "active" or account.get("isEnabled") is not True
            or account.get("isActive") is not True or account.get("needsReconnection") is not False
            or account.get("parkedAt", True) is not None or not account.get("username")):
        raise NotReady("Check the model and connected Instagram account.")
    cooldown = account.get("rateLimitedUntil", "")
    if cooldown is not None:
        try:
            until = datetime.fromisoformat(cooldown)
            if until.utcoffset() is None:
                raise ValueError
        except (TypeError, ValueError) as exc:
            raise NotReady("Account availability needs verification.") from exc
        if until > now:
            raise NotReady("The account is temporarily rate limited.")
    return account["username"]


def instagram_options(kind, files, caption, ai, *, generated, eligible):
    if kind not in FORMATS or kind not in eligible:
        raise NotReady("This format is unavailable for the destination.")
    if type(ai) is not bool or (generated and not ai):
        raise NotReady("Confirm the media disclosure. Generated media needs the AI label.")
    if len(caption) > 2200 or (kind == "story" and caption.strip()):
        raise NotReady("Limit captions to 2,200 characters. Leave Story captions empty.")
    if (kind == "carousel" and not 2 <= len(files) <= 20) or (kind != "carousel" and len(files) != 1):
        raise NotReady("Choose the format that matches this collection.")
    for file in files:
        if file["mime"] in ("image/jpeg", "image/png"):
            if kind in ("reel", "trial") or not 0 < file["size"] <= 8_000_000:
                raise NotReady("Check the image format or size before posting.")
        elif file["mime"] == "video/mp4":
            limit = {"story": 60, "carousel": 90, "reel": 900, "trial": 900}.get(kind, 0)
            try:
                seconds = float(file["duration"])
            except (KeyError, ValueError, TypeError) as exc:
                raise NotReady("Video duration unavailable.") from exc
            if not isfinite(seconds) or not 0 < seconds <= limit:
                raise NotReady("Video duration or format is incompatible.")
        else:
            raise NotReady("Unsupported file type.")
    options = {"isAiGenerated": ai}
    if kind == "story":
        options["contentType"] = "story"
    if kind == "trial":
        options["trialParams"] = {"graduationStrategy": "MANUAL"}
    return options
