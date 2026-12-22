"""Owner-only local reporting. Never poll providers from this page."""
from datetime import datetime, timedelta, time

from django.conf import settings
from django.db.models import Count, OuterRef, Q, Subquery, Sum, Value
from django.db.models.functions import Coalesce
from django.http import Http404
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from .models import CandidateReview, SpendEntry
from .review import candidates


@never_cache
@require_GET
def activity(request):
    if settings.PRODUCTION and not settings.SOFT_LAUNCH:
        raise Http404
    periods = {"7": "7 days", "30": "30 days", "90": "90 days", "all": "All recorded dates"}
    period = request.GET.get("period", "30")
    if period not in periods:
        raise Http404
    ledger = SpendEntry.objects.all()
    outputs = candidates(request.user)
    if period != "all":
        first = timezone.localdate() - timedelta(days=int(period) - 1)
        start = timezone.make_aware(datetime.combine(first, time.min))
        ledger = ledger.filter(created_at__gte=start)
        outputs = outputs.filter(created_at__gte=start)
    payments = ledger.values("provider").annotate(
        billed=Sum("actual", default=0), holds=Sum("reserved", filter=Q(actual=None), default=0),
        open_count=Count("pk", filter=Q(actual=None)),
    ).order_by("provider")
    latest = CandidateReview.objects.filter(output=OuterRef("pk")).values("decision")[:1]
    groups = outputs.annotate(decision=Coalesce(Subquery(latest), Value("pending"))).values(
        "generation__profile__name", "generation__snapshot__engine"
    ).annotate(
        total=Count("pk"), approved=Count("pk", filter=Q(decision="approved")),
        rejected=Count("pk", filter=Q(decision="rejected")),
        pending=Count("pk", filter=Q(decision="pending")),
    ).order_by("generation__profile__name", "generation__snapshot__engine")
    from config.workspace import spending
    return render(request, "activity.html", dict(
        **spending(), transactions=ledger.order_by("-created_at")[:30],
        periods=periods, period=period, payments=payments, groups=groups,
        billed=sum(p["billed"] for p in payments), holds=sum(p["holds"] for p in payments),
        outstanding=SpendEntry.objects.filter(actual=None).aggregate(total=Sum("reserved", default=0))["total"],
    ))
