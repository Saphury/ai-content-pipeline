"""Offline planning and development sample imports. No network calls or provider credentials."""
from decimal import Decimal
import re
import subprocess

from django import forms
from django.conf import settings
from django.db import DatabaseError
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from .sample_results import preview, sample_files
from .sources import SourceForm, import_files
from .images import InvalidImage
from .storage import StorageError


# Free-tier event prices in ten-thousandths of a US dollar.
RATES = {
    "instagram": ("apify/instagram-scraper", 0, 27),
    "reels": ("apify/instagram-reel-scraper", 10, 26),
    "tiktok": ("clockworks/tiktok-scraper", 10, 37),
}


class PlanForm(forms.Form):
    feed = forms.ChoiceField(label="Media", choices=[
        ("instagram", "Instagram · Posts and carousels"), ("reels", "Instagram · Reels"),
        ("tiktok", "TikTok · Videos and photo posts"),
        ("stories", "Instagram · Stories"), ("highlights", "Instagram · Highlights")])
    target = forms.CharField(max_length=250, label="Profile handle or public post URL")
    limit = forms.TypedChoiceField(label="Maximum results", coerce=int, initial=50,
                                   choices=[(n, n) for n in (10, 25, 50, 100, 200, 500)])
    window = forms.ChoiceField(label="Filter retrieved results", choices=[
        ("all", "All dates"), ("7", "Last 7 days"), ("30", "Last 30 days"),
        ("90", "Last 90 days"), ("custom", "Custom range")])
    start = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}))
    end = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}))
    sort = forms.ChoiceField(label="Sort retrieved results", choices=[
        ("recent", "Most recent"), ("views", "Most viewed"), ("likes", "Most liked")])

    def clean(self):
        values = super().clean()
        feed, target = values.get("feed"), values.get("target")
        if not feed or not target:
            return values
        if re.match(r"https://(?:www\.)?instagram\.com/stories/[^/?#]+/[0-9]+(?:[/?#]|$)", target, re.I):
            raise forms.ValidationError(
                "Single Story retrieval is unverified. No account search was started. "
                "Use manual import for this Story."
            )
        if feed not in RATES:
            raise forms.ValidationError("Availability and pricing are unverified. Use manual import for now.")
        tik = feed == "tiktok"
        handle = r"[A-Za-z0-9_][A-Za-z0-9_.]{0,23}" if tik else r"[A-Za-z0-9_.]{1,30}"
        domain = r"https://(?:www\.)?" + (r"tiktok\.com/@" if tik else r"instagram\.com/")
        if not tik:
            section = "reels?" if feed == "reels" else "p"
            match = re.fullmatch(domain + rf"(?:{handle}/)?({section})/([A-Za-z0-9_-]+)/?", target)
            if match:
                path = "reel" if feed == "reels" else "p"
                target = values["target"] = f"https://www.instagram.com/{path}/{match[2]}/"
        post = (handle + r"/(?:video|photo)/[0-9]+" if tik else
                ("reel/" if feed == "reels" else "p/") + r"[A-Za-z0-9_-]+")
        if re.fullmatch(domain + post + "/?", target):
            values["limit"] = 1
        elif not (re.fullmatch(r"@?" + handle, target) or re.fullmatch(domain + handle + "/?", target)):
            self.add_error("target", "Use a matching handle or a full HTTPS link without tracking parameters.")
        if values.get("window") == "custom":
            if not values.get("start") or not values.get("end") or values["start"] > values["end"]:
                raise forms.ValidationError("Choose both dates in chronological order.")
        return values


@never_cache
@require_http_methods(["GET", "HEAD", "POST"])
def plan(request):
    form = PlanForm(request.POST if request.method == "POST" else None)
    context = {"form": form}
    if form.is_valid():
        values = form.cleaned_data
        cap = values["limit"]
        direct_reel = values["feed"] == "reels" and cap == 1
        actor, start, rate = RATES["instagram" if direct_reel else values["feed"]]
        context.update(samples=preview(values), actor=actor, cap=cap, estimate=Decimal(start + cap * rate) / 10000,
                       tiktok=values["feed"] == "tiktok")
        result = import_samples(request, context)
        if result:
            return result
    return render(request, "plan.html", context)



def import_samples(request, context):
    if not settings.PRODUCTION:
        importing = request.POST.get("action") == "import"
        destination = SourceForm({
            "profile": request.POST.get("profile"), "route": request.POST.get("route"),
            "platform": "tiktok" if context["tiktok"] else "instagram",
        } if importing else None)
        context["destination"] = destination
        if importing:
            ids = request.POST.getlist("selected")
            rows = [row for row in context["samples"] if row["id"] in ids]
            if not rows or len(rows) != len(ids):
                context["problem"] = "Choose one or more distinct previews from these results."
            elif destination.is_valid():
                try:
                    if sum(len(row["frames"]) for row in rows) > 20:
                        raise InvalidImage("Select up to 20 files including carousel slides.")
                    import_files(request.user, list(sample_files(rows)), destination,
                                 group_sizes=[len(row["frames"]) for row in rows])
                except InvalidImage as exc:
                    context["problem"] = str(exc)
                except (DatabaseError, StorageError, subprocess.SubprocessError, OSError):
                    context["problem"] = "Import unconfirmed. Check recent imports before retrying."
                else:
                    return redirect("sources")
            else:
                context["problem"] = "Choose an active model and a valid next step."
