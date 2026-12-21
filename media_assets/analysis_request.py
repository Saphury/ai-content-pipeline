"""Explicit owner request. No automatic retries."""
from base64 import b64encode
from decimal import Decimal
from io import BytesIO
import json
from urllib.request import Request, build_opener

from django.conf import settings
from django.core import signing
from django.db import transaction
from django.db.models import F
from PIL import Image, ImageOps

from .kie_development import development_key
from .apify_probe import NoRedirect
from . import structured
from .analysis_copy import video_input
from .gemini_trial import ENDPOINT
from .models import SpendEntry, SourceAnalysis
from .spending import check_budget, SpendBlocked
from .storage import MAX_VIDEO_BYTES
from .uploads import ready_images, fetch_image

HOLD = Decimal("0.01")
SIGNER = signing.TimestampSigner(salt="structured-analysis")


def available():
    return settings.KIE_ANALYSIS_ENABLED and (not settings.PRODUCTION or settings.SOFT_LAUNCH)


def supported(record):
    return not record.duration_ms or (record.content_type == "video/mp4"
                                     and 0 < record.duration_ms <= 20000 and 0 < record.size_bytes <= MAX_VIDEO_BYTES)


def offer(record):
    config, job = structured.identity(record)
    entry = SpendEntry.objects.filter(pk=job).first()
    if SourceAnalysis.objects.filter(original=record, configuration=config).exists():
        return {"analysis_saved": True, "analysis_bill": entry}
    if entry:
        return {"analysis_blocked": True, "analysis_bill": entry}
    if available() and supported(record):
        return {"analysis_ticket": SIGNER.sign(str(job))}
    return {"analysis_unsupported": available()}


def payload(owner, record):
    _, data = fetch_image(owner, record.pk, source=True)
    if record.duration_ms:
        mime = "video/mp4"
        data = video_input(data)
        suffix = structured.VIDEO_INSTRUCTION + f" Source duration {record.duration_ms / 1000:g} seconds."
    else:
        mime = "image/jpeg"
        suffix = " This is a still. Leave motion and audio empty."
        with Image.open(BytesIO(data)) as image:
            preview = ImageOps.exif_transpose(image).convert("RGB")
            preview.thumbnail((768, 768))
            preview.info.clear()
            buffer = BytesIO()
            preview.save(buffer, "JPEG")
            data = buffer.getvalue()
    if not supported(record) or not 0 < len(data) <= (MAX_VIDEO_BYTES if record.duration_ms else 1048576):
        raise ValueError("Unsupported input.")
    parts = [{"text": structured.INSTRUCTION + suffix},
             {"inline_data": {"mime_type": mime, "data": b64encode(data).decode("ascii")}}]
    return {"stream": True, "contents": [{"role": "user", "parts": parts}],
            "generationConfig": {"thinkingConfig": {"includeThoughts": False, "thinkingLevel": "low"}}}


def stream(key, body):
    request = Request(ENDPOINT, data=json.dumps(body).encode(),
                      headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"})
    with build_opener(NoRedirect).open(request, timeout=60) as response:
        raw = response.read(262145)
    if len(raw) > 262144:
        raise ValueError("Response too large.")
    yield from raw.decode().splitlines()


def analyze(owner, record, ticket):
    if (not available() or not transaction.get_autocommit() or not owner.is_active
            or not owner.is_owner or record.owner_id != owner.pk or not supported(record)):
        raise SpendBlocked("Analysis disabled.")
    _, job = structured.identity(record)
    if SIGNER.unsign(ticket, max_age=900) != str(job):
        raise SpendBlocked("Source changed.")
    eligible = ready_images(owner, source=True).filter(
        pk=record.pk, sha256=record.sha256, source__route="generate")
    current = eligible.get()
    saved = structured.cached(current)
    if saved:
        return saved, True
    key = settings.KIE_API_KEY if settings.PRODUCTION else development_key()
    body = payload(owner, current)
    with transaction.atomic(durable=True):
        current = eligible.select_for_update(of=("self",)).get()
        saved = structured.cached(current)
        if saved:
            return saved, True
        check_budget(job, HOLD, provider="Kie.ai",
                     limits=(settings.KIE_DAILY_USD, settings.KIE_MONTHLY_USD))
        if SpendEntry.objects.filter(provider="Kie.ai", actual__gt=F("reserved")).exists():
            raise SpendBlocked("Review overrun.")
        SpendEntry.objects.create(job=job, provider="Kie.ai", model_name=structured.MODEL,
                                  endpoint="structured-analysis", estimate=HOLD, reserved=HOLD)
    structured.complete(owner, current, stream(key, body))
    return structured.cached(current), False
