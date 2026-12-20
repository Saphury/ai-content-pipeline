"""Single-use development image and video trials. No implicit dispatch."""
from decimal import Decimal
from io import BytesIO
import json
import re
from urllib.parse import urlsplit
from urllib.request import Request, build_opener
from uuid import UUID

from django.conf import settings
from django.db import transaction
from PIL import Image

from media_assets.apify_probe import NoRedirect
from media_assets.kie_development import development_key
from media_assets.models import SpendEntry
from media_assets.spending import check_budget, reconcile, SpendBlocked
from media_assets.storage import private_store, LocalStore, KeyOccupied

JOB = UUID("59a758ae-a149-4817-9f69-40312287d04b")
KEY = "media/" + JOB.hex
PRICE = Decimal("0.09")
MODEL = "nano-banana-pro"
PROMPT = ("Vertical studio photograph of a tiny scarlet folded origami sailboat floating on "
          "a shallow pool of deep teal water. Single warm shaft of angled sunlight, delicate "
          "concentric ripples and luminous caustics. Crisp paper creases, restrained gallery "
          "composition with generous negative space above. No people, no lettering.")


def api(route, body=None):
    request = Request("https://api.kie.ai/api/v1/" + route,
                      data=json.dumps(body).encode() if body else None,
                      headers={"Authorization": "Bearer " + development_key(),
                               "Content-Type": "application/json"})
    with build_opener(NoRedirect).open(request, timeout=40) as response:
        result = json.loads(response.read(262144), parse_float=Decimal)
    if result.get("code") != 200:
        raise SpendBlocked("Provider request unsuccessful.")
    return result["data"]


VIDEO_JOB = UUID("4a27e73a-2ef3-42ef-95ff-300ee20c632e")
VIDEO_MODEL = "wan/3-0-video"


def submit(*, video=False):
    job = VIDEO_JOB if video else JOB
    model = VIDEO_MODEL if video else MODEL
    price = Decimal("0.08") if video else PRICE
    inputs = ({"prompt": PROMPT + " The boat drifts gently right. Locked camera. Soft water sounds.",
               "resolution": "480P", "aspect_ratio": "9:16", "duration": 2, "audio": True}
              if video else {"prompt": PROMPT, "image_input": [], "aspect_ratio": "9:16",
                             "resolution": "1K", "output_format": "png"})
    if (settings.PRODUCTION or not transaction.get_autocommit()
            or not isinstance(private_store(), LocalStore) or SpendEntry.objects.filter(pk=job).exists()):
        raise SpendBlocked("Unavailable or already recorded.")
    before = api("chat/credit")
    if before < price / Decimal("0.005"):
        raise SpendBlocked("Insufficient existing credits.")
    with transaction.atomic(durable=True):
        check_budget(job, price, provider="Kie.ai",
                     limits=(settings.KIE_DAILY_USD, settings.KIE_MONTHLY_USD))
        entry = SpendEntry.objects.create(job=job, provider="Kie.ai", endpoint="createTask",
                                          model_name=model, estimate=price, reserved=price)
    try:
        result = api("jobs/createTask", {"model": model, "input": inputs})
        task = result["taskId"]
        if not re.fullmatch("[a-zA-Z0-9_-]{1,64}", task):
            raise ValueError
        entry.provider_run = task
        entry.save(update_fields=["provider_run"])
    except Exception:
        reconcile(job, "unknown")
        raise SpendBlocked("Submission uncertain. Do not retry.") from None
    return before


def retrieve(url, *, video=False):
    parsed = urlsplit(url)
    if parsed.scheme != "https" or parsed.netloc not in {"tempfile.aiquickdraw.com"}:
        raise ValueError("Unrecognized delivery host.")
    with build_opener(NoRedirect).open(url, timeout=45) as response:
        data = response.read(10_000_001)
    if len(data) > 10_000_000:
        raise ValueError("Oversized output.")
    if video:
        from django.core.files.uploadedfile import SimpleUploadedFile
        from media_assets.videos import inspect_video
        _, _, _, w, h, ms = inspect_video(SimpleUploadedFile("trial.mp4", data, "video/mp4"))
        size = (w, h, ms)
    else:
        size = png_size(data)
    key = "media/" + VIDEO_JOB.hex if video else KEY
    store = private_store()
    try:
        store.put(key, data, "video/mp4" if video else "image/png")
    except KeyOccupied:
        pass
    if store.read(key) != data:
        raise ValueError("Storage verification failed.")
    return size


def png_size(data):
    with Image.open(BytesIO(data), formats=["PNG"]) as image:
        if max(image.size) > 2048 or image.is_animated:
            raise ValueError("Unexpected output.")
        image.load()
        return image.size


def poll(*, video=False):
    job = VIDEO_JOB if video else JOB
    model = VIDEO_MODEL if video else MODEL
    if settings.PRODUCTION or not isinstance(private_store(), LocalStore):
        raise SpendBlocked("Development only.")
    entry = SpendEntry.objects.get(pk=job, provider_run__isnull=False)
    result = api("jobs/recordInfo?taskId=" + entry.provider_run)
    if result["taskId"] != entry.provider_run or result["model"] != model:
        raise ValueError("Task mismatch.")
    state = result["state"]
    if state in ("waiting", "queuing", "generating"):
        return state, None
    if state not in ("success", "fail"):
        raise ValueError("Unexpected task state.")
    credits = result.get("creditsConsumed")
    cost = None if credits is None else Decimal(str(credits)) * Decimal("0.005")
    reconcile(job, "succeeded" if state == "success" else "failed", cost)
    if state == "fail":
        return state, None
    url, = json.loads(result["resultJson"])["resultUrls"]
    return state, retrieve(url, video=video)


def register_trial(owner, *, video=False):
    """Index already verified local trial bytes without contacting Kie."""
    from hashlib import sha256
    from django.core.files.uploadedfile import SimpleUploadedFile
    from media_assets.models import GenerationOutput
    from media_assets.videos import inspect_video

    store = private_store()
    if settings.PRODUCTION or not isinstance(store, LocalStore) or not owner.is_owner:
        raise SpendBlocked("Development owner required.")
    entry = SpendEntry.objects.get(pk=VIDEO_JOB if video else JOB, provider="Kie.ai",
                                   model_name=VIDEO_MODEL if video else MODEL,
                                   endpoint="createTask", result="succeeded")
    data = store.read("media/" + entry.pk.hex)
    prompt = PROMPT
    ms = None
    if video:
        _, _, _, w, h, ms = inspect_video(SimpleUploadedFile("trial.mp4", data, "video/mp4"))
        prompt += " The boat drifts gently right. Locked camera. Soft water sounds."
    else:
        w, h = png_size(data)
    return GenerationOutput.objects.get_or_create(
        spend=entry, owner=owner, sha256=sha256(data).hexdigest(),
        defaults=dict(prompt=prompt, content_type="video/mp4" if video else "image/png",
                      width=w, height=h, duration_ms=ms, byte_size=len(data)))
