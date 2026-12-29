"""Account discovery with separate live and offline sample paths."""
from datetime import timedelta
from decimal import Decimal
from hashlib import sha256
import re

from django import forms
from django.conf import settings
from django.http import Http404
from django.core.cache import cache
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from profiles.saved_accounts import picker_context
from . import apify_access
from .discovery_live import account
from .sample_results import preview
from .sourcing import RATES, import_samples


def quantities(label, options):
    return forms.TypedChoiceField(label=label, choices=[(n, n) for n in options], coerce=int)


class DiscoveryForm(forms.Form):
    platform = forms.ChoiceField(choices=[("instagram", "Instagram"), ("tiktok", "TikTok")])
    account = forms.CharField(label="Username or profile URL", max_length=150)
    kind = forms.ChoiceField(label="Content type", choices=[
        ("all", "All feed content"), ("videos", "Reels or videos"), ("photos", "Photos and carousels")])
    window = forms.ChoiceField(label="Time period", initial="30", choices=[
        *[(str(n), f"Last {n} days") for n in (7, 30, 90, 180)],
        ("365", "Last year"), ("all", "All available history"), ("custom", "Custom date range")])
    start = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}))
    end = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}))
    limit = quantities("Maximum retrieval quantity", (50, 100, 200, 500, 1000))
    display = quantities("Results to display", (10, 25, 50))
    sort = forms.ChoiceField(label="Rank by", choices=[
        ("recent", "Most recent"), ("views", "Most views"), ("likes", "Most likes"),
        ("comments", "Most comments")])
    hide_used = forms.BooleanField(label="Hide previously used content", required=False)

    def clean(self):
        data = super().clean()
        tik = data.get("platform") == "tiktok"
        domain = r"tiktok\.com/@" if tik else r"instagram\.com/"
        handle = r"[a-z0-9_][a-z0-9_.]{0,23}" if tik else r"[a-z0-9_.]{1,30}"
        match = re.fullmatch(rf"(?:@?|https://(?:www\.)?{domain})({handle})/?",
                             data.get("account", "").lower())
        if not match or match[1].endswith(".") or ".." in match[1]:
            self.add_error("account", "Enter a username or a matching HTTPS profile URL.")
        else:
            data["account"] = match[1]
        if data.get("window") == "custom":
            if not data.get("start") or not data.get("end") or data["start"] > data["end"]:
                raise forms.ValidationError("Choose both dates in chronological order.")
        return data


def retrieve(rows, start, end, limit):
    eligible = (r for r in rows if (not start or start <= r["recent"]) and r["recent"] <= end)
    return sorted(eligible, key=lambda r: r["recent"], reverse=True)[:limit]


def rank(rows, sort, display, hide_used):
    visible = (r for r in rows if not hide_used or not r["used"])
    return sorted(visible, key=lambda r: (r[sort] is not None, r[sort]), reverse=True)[:display]


def examples(platform, kind, start, end, limit):
    feeds = ["tiktok"] if platform == "tiktok" else ["instagram", "reels"]
    rows = []
    for feed in feeds:
        for i, row in enumerate(preview(dict(feed=feed, limit=50, window="all", sort="recent"))):
            video = row["kind"] in ("Reel", "Video")
            if kind == "all" or video == (kind == "videos"):
                rows.append(dict(row, comments=(3, 14, 2, 7)[i], used=i == 1))
    return retrieve(rows, start, end, limit)


@never_cache
@require_http_methods(["GET", "HEAD", "POST"])
def discovery(request):
    if apify_access.disabled():
        raise Http404
    form = DiscoveryForm(request.POST if request.method == "POST" else None)
    context = {"form": form, **picker_context()}
    if form.is_valid():
        d = form.cleaned_data
        platform, kind, cap = d["platform"], d["kind"], d["limit"]
        end = timezone.localdate()
        if d["window"] == "custom":
            start, end = d["start"], d["end"]
        else:
            start = None if d["window"] == "all" else end - timedelta(days=int(d["window"]) - 1)
        if settings.PRODUCTION or request.POST.get("mode") == "live":
            result = account(request, context, d, start, end, rank)
            return result or render(request, "discovery.html", context)
        scope = (request.user.pk, platform, d["account"], kind, start, end, cap, timezone.localdate())
        key = "discovery:sample:" + sha256(repr(scope).encode()).hexdigest()
        rows = cache.get_or_set(key, lambda: examples(platform, kind, start, end, cap), 900)
        tik = platform == "tiktok"
        actor, fee, rate = RATES["reels" if not tik and kind == "videos" else platform]
        context.update(samples=rank(rows, d["sort"], d["display"], d["hide_used"]),
                       retrieved=len(rows), tiktok=tik, discovery=True, actor=actor, cap=cap,
                       estimate=Decimal(fee + cap * rate) / 10000)
        result = import_samples(request, context)
        if result:
            return result
    return render(request, "discovery.html", context)
