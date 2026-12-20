"""Development-only still analysis with an injected offline stream fixture."""
from decimal import Decimal, ROUND_CEILING
from hashlib import sha256
from io import BytesIO
from uuid import NAMESPACE_URL, uuid5

from django.conf import settings
from django.db import transaction
from django.db.models import F
from PIL import Image, ImageOps

from . import gemini
from .models import SourceAnalysis, SpendEntry
from .spending import SpendBlocked, check_budget, reconcile
from .uploads import fetch_image, ready_images

PROVIDER = "Kie.ai"
MODEL = "gemini-offline-fixture"
HOLD = Decimal("0.01")  # Simulated reservation only


def simulate(owner, record, stream):
    if (settings.PRODUCTION or not transaction.get_autocommit()
            or not owner.is_active or not owner.is_owner):
        raise SpendBlocked("Development owner session required.")
    revision = sha256(gemini.IMAGE_INSTRUCTION.encode()).hexdigest()
    config = f"kie:{MODEL}:jpeg768-v1:{revision}"
    job = uuid5(NAMESPACE_URL, f"{owner.pk}/{record.sha256}/{config}")
    eligible = ready_images(owner, source=True).filter(
        pk=record.pk, sha256=record.sha256, source__route="generate", duration_ms__isnull=True)
    with transaction.atomic(durable=True):
        current = eligible.select_for_update(of=("self",)).get()
        cached = SourceAnalysis.objects.filter(original=current, configuration=config).first()
        if cached:
            return cached.observations
    try:
        _, data = fetch_image(owner, current.pk, source=True)
        buffer = BytesIO()
        with Image.open(BytesIO(data)) as image:
            preview = ImageOps.exif_transpose(image).convert("RGB")
            preview.thumbnail((768, 768))
            preview.info.clear()
            preview.save(buffer, "JPEG")
        request = gemini.image_request(buffer.getvalue())
    except Exception:
        raise SpendBlocked("Preview unavailable.") from None

    with transaction.atomic(durable=True):
        eligible.select_for_update(of=("self",)).get()
        check_budget(job, HOLD, provider=PROVIDER,
                     limits=(getattr(settings, "KIE_DAILY_USD", 0),
                             getattr(settings, "KIE_MONTHLY_USD", 0)))
        if SpendEntry.objects.filter(provider=PROVIDER, actual__gt=F("reserved")).exists():
            raise SpendBlocked("Review provider overrun.")
        SpendEntry.objects.create(job=job, provider=PROVIDER, endpoint="offline-still",
                                  model_name=MODEL, estimate=HOLD, reserved=HOLD)

    try:
        description, credits = gemini.read_stream(stream(request))
        billed = (credits * Decimal("0.005")).quantize(Decimal("0.000001"), rounding=ROUND_CEILING)
        facts = dict(description=description, job=str(job), credits=str(credits))
    except Exception:
        reconcile(job, "unknown")
        raise SpendBlocked("Analysis unresolved. Check billing before retrying.") from None

    reconcile(job, "succeeded", billed)
    try:
        with transaction.atomic(durable=True):
            eligible.select_for_update(of=("self",)).get()
            SourceAnalysis.objects.create(original=current, configuration=config, observations=facts)
        return facts
    except Exception:
        raise SpendBlocked("Billing recorded but analysis unavailable. Do not resubmit.") from None
