"""Offline Upload-Post request plans. No transport, credentials or media URLs."""
from datetime import timedelta, timezone
from re import fullmatch
from uuid import UUID, uuid5

from .preflight import NotReady, checked_account, instagram_options


def schedule_date(when, now):
    if (when.utcoffset() is None or now.utcoffset() is None
            or not now < when <= now + timedelta(days=365)):
        raise NotReady("Choose a future time within 365 days.")
    return when.astimezone(timezone.utc).isoformat()


def upload_plan(draft, mapping, remote, platform, intent, now, *, eligible, privacy=None):
    """Plan one destination per owner action. Reuse the intent UUID on retries."""
    if not isinstance(intent, UUID) or not mapping or mapping.profile_id != draft.profile_id:
        raise NotReady("Check the requested action and model.")
    account = checked_account(mapping, remote, platform)
    files = draft.batch.files
    kind = draft.kind
    options = instagram_options(kind, files, draft.caption, draft.disclosure,
                                generated=bool(draft.batch.candidate_id), eligible=eligible)
    video = len(files) == 1 and files[0]["mime"] == "video/mp4"
    if platform != "instagram":
        if kind == "trial" or (not video and any(f["mime"] == "video/mp4" for f in files)):
            raise NotReady("Use manual publishing for this format.")
        if platform == "facebook":
            if draft.disclosure and not video:
                raise NotReady("Apply the Facebook image disclosure manually.")
            options = {"facebook_page_id": account}
            if video:
                if kind == "reel" and not 3 <= float(files[0]["duration"]) <= 90:
                    raise NotReady("Facebook Reels require 3 to 90 seconds.")
                options.update(facebook_media_type="STORIES" if kind == "story" else "REELS",
                               facebook_is_ai_generated=draft.disclosure)
            elif kind == "story":
                options["facebook_media_type"] = "STORIES"
        else:
            if kind == "story" or privacy not in ("PUBLIC_TO_EVERYONE", "MUTUAL_FOLLOW_FRIENDS",
                                                  "FOLLOWER_OF_CREATOR", "SELF_ONLY"):
                raise NotReady("Check TikTok format and select an available audience.")
            options = {"privacy_level": privacy, "tiktok_is_ai_generated": draft.disclosure}
    key = str(uuid5(intent, platform))
    fields = {"user": mapping.creator, "platform[]": platform, "title": draft.caption,
              "request_id": key, **options}
    if draft.proposed_at is not None:
        fields["scheduled_date"] = schedule_date(draft.proposed_at, now)
    else:
        fields["async_upload"] = True
    return {"method": "POST", "path": "/api/upload" if video else "/api/upload_photos",
            "headers": {"Idempotency-Key": key}, "fields": fields,
            "file_field": "video" if video else "photos[]"}


def followup_plan(action, identifier, *, when=None, now=None):
    """Use only stored IDs from the matching destination."""
    if not isinstance(identifier, str) or not fullmatch(r"[A-Za-z0-9_-]{1,128}", identifier):
        raise NotReady("Invalid provider identifier.")
    if action in ("job_id", "request_id"):
        return {"method": "GET", "path": f"/api/uploadposts/status?{action}={identifier}"}
    path = f"/api/uploadposts/schedule/{identifier}"
    if action == "cancel":
        return {"method": "DELETE", "path": path}
    if action == "reschedule" and when and now:
        return {"method": "PATCH", "path": path, "json": {"scheduled_date": schedule_date(when, now)}}
    raise NotReady("Check the requested schedule change.")
