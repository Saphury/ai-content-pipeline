"""Opt-in development retrieval. Each Instagram shortcode has one durable reservation."""
from decimal import Decimal
import os
from pathlib import Path
import re
from uuid import NAMESPACE_URL, uuid5

from django.conf import settings
from django.core import signing
from django.core.cache import cache
from django.db import connection

from .apify_probe import _submit, poll
from .models import SpendEntry
from .sourcing import RATES
from .spending import SpendBlocked


def instagram(request, url, context):
    match = re.fullmatch(r"https://www\.instagram\.com/(p|reel)/([a-zA-Z0-9_-]+)/", url)
    path = os.environ.get("C5_TOKEN_FILE")
    if settings.PRODUCTION or not match or not path:
        context["problem"] = "No saved match. Live retrieval is off for this link. Use manual import."
        return
    job = uuid5(NAMESPACE_URL, "pipeline/c5e/instagram/" + match[2])
    key = f"direct:{job}"
    item = cache.get(key)
    if item:
        return item
    entry = SpendEntry.objects.filter(job=job).first()
    action = request.POST.get("action")
    token = Path(path).read_text().strip()
    if not token:
        raise SpendBlocked("Development token missing.")
    if not entry:
        _, start, rate = RATES["instagram"]
        price = str(Decimal(start + rate) / 10000)
        identity = [request.user.pk, url, price]
        if action != "retrieve":
            context.update(quote=signing.dumps(identity, salt="retrieve"), price=price, url=url)
            return
        if signing.loads(request.POST.get("quote", ""), salt="retrieve", max_age=900) != identity:
            raise signing.BadSignature
        if not connection.get_autocommit():
            raise SpendBlocked("A committed reservation is required.")
        body = dict(directUrls=[url], resultsType="reels" if match[1] == "reel" else "posts", resultsLimit=1)
        _submit(token, job, "instagram", body, False)
    details = {}
    status, cost, rows = poll(token, job, "instagram", details=details)
    context["cost"] = cost
    if status == "pending" or cost is None:
        context["pending"] = True
        return
    if details.get("restricted"):
        reason = "an age restriction" if details.get("age") else "restricted access"
        context["problem"] = f"Apify reported {reason}. This post cannot be retrieved. No automatic retry."
        return
    if not rows:
        context["problem"] = "Apify returned no usable post. No automatic retry. Try manual import."
        return
    if rows[0].get("shortCode") != match[2]:
        context["problem"] = "The returned post did not match this link. Import blocked."
        return
    item = dict(row=rows[0], job=str(job), store="", cost=cost)
    cache.set(key, item, 900)
    return item
