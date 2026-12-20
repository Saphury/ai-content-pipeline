"""One approved synthetic development trial, permanently keyed in the local ledger."""
from decimal import Decimal, ROUND_CEILING
import json
from urllib.request import build_opener, HTTPRedirectHandler, Request
from uuid import UUID

from django.conf import settings
from django.db import transaction

from media_assets.gemini import read_stream
from media_assets.gemini_trial import trial_request, video_trial_request
from media_assets.models import SpendEntry
from media_assets.spending import check_budget, reconcile, SpendBlocked

JOB = UUID("14719462-bf32-4717-86cc-24261f80421c")
HOLD = Decimal("0.01")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


VIDEO_JOB = UUID("6b84fe12-0606-4365-86d8-40b198fc2a32")


def run(key):
    return _run(key, JOB, trial_request, HOLD)


def run_video(key=None):
    if key is None:
        from media_assets.kie_development import development_key
        key = development_key()
    # Include the previous still in the cumulative provider allowance.
    return _run(key, VIDEO_JOB, video_trial_request, HOLD + Decimal("0.000300"))


def _run(key, job, build, allowance):
    if (settings.PRODUCTION or settings.DATABASES["default"]["HOST"] != "127.0.0.1"
            or not transaction.get_autocommit() or not key or SpendEntry.objects.filter(pk=job).exists()):
        raise SpendBlocked("Trial disabled or already recorded.")
    opener = build_opener(NoRedirect)
    headers = {"Authorization": "Bearer " + key, "Content-Type": "application/json"}

    def balance():
        request = Request("https://api.kie.ai/api/v1/chat/credit", headers=headers)
        with opener.open(request, timeout=15) as response:
            info = json.loads(response.read(8192), parse_float=Decimal)
        if info.get("code") != 200 or type(info.get("data")) not in (int, Decimal):
            raise SpendBlocked("Balance unavailable.")
        return Decimal(info["data"])

    before = balance()
    if before < 2:
        raise SpendBlocked("Insufficient existing credits for reservation.")
    url, body = build()
    request = Request(url, data=json.dumps(body).encode(), headers=headers)
    with transaction.atomic(durable=True):
        check_budget(job, HOLD, provider="Kie.ai", limits=(allowance, allowance))
        SpendEntry.objects.create(job=job, provider="Kie.ai", endpoint="streamGenerateContent",
                                  model_name="gemini-3-8-flash", estimate=HOLD, reserved=HOLD)
    try:
        with opener.open(request, timeout=60) as response:
            raw = response.read(262145)
        if len(raw) > 262144:
            raise ValueError
        text, credits = read_stream(raw.decode().splitlines())
        cost = (credits * Decimal("0.005")).quantize(Decimal("0.000001"), rounding=ROUND_CEILING)
        reconcile(job, "succeeded", cost)
    except Exception:
        reconcile(job, "unknown")
        raise
    try:
        delta = before - balance()
    except Exception:
        delta = None
    return text, credits, delta
