"""Development Highlights workspace and offline samples."""
from functools import lru_cache
import re

from django import forms
from django.conf import settings
from django.http import Http404, HttpResponse
from django.shortcuts import render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe, require_http_methods

from profiles.saved_accounts import picker_context
from . import apify_access
from .highlights import live
from .sample_results import sample_files
from .sourcing import import_samples


def collection(key, title, labels):
    return dict(key=key, title=title, items=[
        dict(id=f"highlight-{key}-{i}", title=label, frames=[1],
             kind="Video" if i == 1 else "Photo")
        for i, label in enumerate(labels)
    ])


COLLECTIONS = [
    collection("travel", "Travel", ["Arrival", "On the road", "Sunset"]),
    collection("studio", "Studio", ["Setup", "Behind the scenes", "Final shot"]),
]
ITEMS = {item["id"]: item for group in COLLECTIONS for item in group["items"]}


class HighlightSearch(forms.Form):
    account = forms.CharField(label="Instagram username or profile URL", max_length=150)

    def clean_account(self):
        match = re.fullmatch(r"(?:@?|https://(?:www\.)?instagram\.com/)([a-z0-9_.]{1,30})/?",
                             self.cleaned_data["account"].lower())
        if not match or match[1].endswith(".") or ".." in match[1]:
            raise forms.ValidationError("Enter a username or Instagram profile URL.")
        return match[1]


@never_cache
@require_http_methods(["GET", "HEAD", "POST"])
def stories(request):
    if apify_access.disabled():
        raise Http404
    form = HighlightSearch(request.POST if request.method == "POST" else None)
    ctx = {"form": form, **picker_context("instagram"), "current": request.GET.get("tab") == "current"}
    if form.is_valid():
        if settings.PRODUCTION or ctx["current"] or request.POST.get("mode") == "live":
            ctx["account"] = form.cleaned_data["account"]
            return live(request, ctx) or render(request, "stories.html", ctx)
        key = request.POST.get("collection")
        ctx.update(account=form.cleaned_data["account"], groups=COLLECTIONS)
        if key:
            group = next((g for g in COLLECTIONS if g["key"] == key), None)
            if not group:
                raise Http404
            ctx.update(group=group, samples=group["items"], tiktok=False,
                       selected=request.POST.getlist("selected"))
            result = import_samples(request, ctx)
            if result:
                return result
    return render(request, "stories.html", ctx)


@lru_cache(maxsize=len(ITEMS))
def sample_bytes(key):
    upload, = sample_files([ITEMS[key]])
    return upload.read(), upload.content_type


@never_cache
@require_safe
def story_preview(request, key):
    if settings.PRODUCTION or key not in ITEMS:
        raise Http404
    data, mime = sample_bytes(key)
    return HttpResponse(data, content_type=mime)
