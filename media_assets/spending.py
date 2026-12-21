"""App-wide USD reservations. No provider calls or web endpoints."""
from datetime import datetime
from decimal import Decimal, InvalidOperation

from django.conf import settings
from django.db import connection, transaction
from django.db.models import Q, Sum
from django.db.models.functions import Coalesce
from django.utils import timezone

from .models import SpendEntry
from .sourcing import RATES


HIGHLIGHT_ACTOR = "khadinakbar/instagram-highlights-scraper"


def highlight_price(feed, limit):
    if feed == "current-stories":
        return Decimal("0.01105") + Decimal("0.003") * limit
    rate = {"highlight-list": "0.002", "highlight-items": "0.003"}[feed]
    return Decimal("0.00005") + Decimal(rate) * limit


class SpendBlocked(ValueError):
    pass


class BudgetExceeded(SpendBlocked):
    def __init__(self, index, provider=False):
        self.period = ("daily", "monthly")[index]
        self.provider = provider
        super().__init__("Insufficient provider budget." if provider else "Insufficient available budget.")


def amount(value):
    try:
        number = Decimal(str(value))
        if (number.is_finite() and 0 <= number < 10**10
                and number == number.quantize(Decimal("0.000001"))):
            return number
    except InvalidOperation:
        pass
    raise SpendBlocked("Invalid USD amount.")


def lock_budget():
    # One transaction-scoped lock across all jobs, including the first empty ledger.
    with connection.cursor() as cursor:
        cursor.execute("SELECT pg_advisory_xact_lock(51750401)")


@transaction.atomic
def reserve_search(job, feed, limit, *, download=False, dated=False):
    """Call once per stable job ID. A repeated ID never authorizes submission."""
    if feed in ("highlight-list", "highlight-items", "current-stories"):
        if download or dated or limit != (25 if feed == "highlight-list" else 100):
            raise SpendBlocked("Unsupported Highlight request.")
        endpoint = HIGHLIGHT_ACTOR
        estimate = highlight_price(feed, limit)
    else:
        if feed not in RATES or type(limit) is not int or limit not in (1, 10, 25, 50, 100, 200, 500, 1000):
            raise SpendBlocked("Unsupported search.")
        endpoint, start, rate = RATES[feed]
        if dated and feed == "tiktok":
            rate += 13
        if download:
            if limit != 1 or feed not in ("reels", "tiktok"):
                raise SpendBlocked("Only single video downloads are supported.")
            rate += 200 if feed == "reels" else 13
        estimate = Decimal(start + rate * limit) / 10000
    hold = max(estimate, Decimal({"tiktok": "0.50", "reels": "0.0073"}.get(feed, "0")))
    check_budget(job, hold, provider="Apify", limits=(
        settings.APIFY_DAILY_USD or settings.DAILY_SPEND_USD,
        settings.APIFY_MONTHLY_USD or settings.MONTHLY_SPEND_USD))
    return SpendEntry.objects.create(job=job, provider="Apify", endpoint=endpoint,
                                     estimate=estimate, reserved=hold)


def check_budget(job, hold, *, provider=None, limits=None):
    """Caller must insert the reservation within the same transaction."""
    lock_budget()
    if SpendEntry.objects.filter(pk=job).exists():
        raise SpendBlocked("Job already recorded. Check its status.")
    if settings.VALIDATION_START and not settings.PRODUCTION:
        start = datetime.fromisoformat(settings.VALIDATION_START)
        if timezone.is_naive(start) or start > timezone.now():
            raise SpendBlocked("Invalid validation start.")
        total = SpendEntry.objects.filter(
            Q(created_at__gte=start) | Q(actual__isnull=True)
        ).aggregate(total=Sum(Coalesce("actual", "reserved")))["total"] or 0
        if total + hold > Decimal("50"):
            raise SpendBlocked("Cumulative development validation budget exhausted.")
    day = timezone.now().replace(hour=0, minute=0, second=0, microsecond=0)
    for index, (since, ceiling) in enumerate(((day, settings.DAILY_SPEND_USD),
                                              (day.replace(day=1), settings.MONTHLY_SPEND_USD))):
        # Unsettled jobs carry forward. Attribute confirmed bills to submission time.
        entries = SpendEntry.objects.filter(Q(created_at__gte=since) | Q(actual__isnull=True))
        used = entries.aggregate(total=Sum(Coalesce("actual", "reserved")))["total"] or 0
        if used + hold > amount(ceiling):
            raise BudgetExceeded(index)
        if provider:
            subtotal = entries.filter(provider=provider).aggregate(
                total=Sum(Coalesce("actual", "reserved")))["total"] or 0
            if subtotal + hold > amount(limits[index]):
                raise BudgetExceeded(index, provider=True)


@transaction.atomic
def reconcile(job, result, billed=None):
    """A failure can still cost money. Release funds only with a confirmed bill."""
    lock_budget()
    entry = SpendEntry.objects.select_for_update().get(pk=job)
    if result not in ("unknown", "failed", "succeeded") or (result == "unknown" and billed is not None):
        raise SpendBlocked("Invalid result.")
    # Concurrent progress checks may observe the same final bill.
    if entry.actual is not None and billed is not None and entry.result == result and entry.actual == amount(billed):
        return entry
    if entry.actual is not None or entry.result not in ("pending", "unknown", result):
        raise SpendBlocked("Conflicting or settled result.")
    entry.result = result
    if billed is not None:
        entry.actual = amount(billed)
        entry.reconciled_at = timezone.now()
    entry.save(update_fields=["actual", "reconciled_at", "result"])
    return entry
