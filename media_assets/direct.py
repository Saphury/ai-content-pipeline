"""Owner-only development import from a private snapshot of reconciled runs."""
import json
import os
from pathlib import Path
import re
import subprocess
from urllib.parse import urlsplit
from urllib.request import build_opener

from django import forms
from django.conf import settings
from django.core import signing
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import DatabaseError
from django.http import Http404
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from .apify_probe import NoRedirect
from .images import InvalidImage
from .sources import SourceForm, import_files
from .storage import MAX_BYTES, MAX_VIDEO_BYTES, StorageError


class LinkForm(forms.Form):
    url = forms.CharField(label="Instagram or TikTok post URL", max_length=500)

    def clean_url(self):
        url = self.cleaned_data["url"].split("?")[0].split("#")[0]
        ig = re.fullmatch(r"https://(?:www\.)?instagram\.com/(?:[\w.]{1,30}/)?(p|reels?)/([\w-]+)/?", url, re.ASCII)
        if ig:
            kind = "p" if ig[1] == "p" else "reel"
            return f"https://www.instagram.com/{kind}/{ig[2]}/"
        tik = re.fullmatch(r"https://(?:www\.)?tiktok\.com/@([\w.]{1,24})/(video|photo)/([0-9]+)/?", url, re.ASCII)
        if tik:
            return f"https://www.tiktok.com/@{tik[1].lower()}/{tik[2]}/{tik[3]}"
        raise forms.ValidationError("Use a direct post link. For Stories and Highlights use manual import.")


def assets(url, row, store):
    key = url.rstrip("/").split("/")[-1]
    if url.startswith("https://www.tiktok.com/"):
        source = LinkForm({"url": row.get("webVideoUrl")})
        if (not source.is_valid() or source.cleaned_data["url"] != url or str(row["id"]) != key
                or "/video/" not in url or row.get("isSlideshow") or len(row["mediaUrls"]) != 1):
            raise ValueError
        link = row["mediaUrls"][0]
        parsed = urlsplit(link)
        if (parsed.scheme != "https" or parsed.netloc != "api.apify.com"
                or not re.fullmatch(r"/v2/key-value-stores/" + re.escape(store) + r"/records/[\w.-]+\.mp4", parsed.path)):
            raise ValueError
        return [(link, True)]
    if row["shortCode"] != key or ("/reel/" in url and row["type"] != "Video"):
        raise ValueError
    parts = row["childPosts"] if row["type"] == "Sidecar" else [row]
    if not 1 <= len(parts) <= 10:
        raise ValueError
    files = []
    for part in parts:
        video = {"Image": False, "Video": True}[part["type"]]
        link = part["videoUrl" if video else "displayUrl"]
        parsed = urlsplit(link)
        if parsed.scheme != "https" or not re.fullmatch(r"[a-zA-Z0-9.-]+\.(cdninstagram\.com|fbcdn\.net)", parsed.netloc):
            raise ValueError
        files.append((link, video))
    return files


def download(files):
    remaining = MAX_VIDEO_BYTES
    uploads = []
    for index, (link, video) in enumerate(files, 1):
        cap = min(remaining, MAX_VIDEO_BYTES if video else MAX_BYTES)
        with build_opener(NoRedirect).open(link, timeout=12) as response:
            data = response.read(cap + 1)
        if not 0 < len(data) <= cap:
            raise InvalidImage("Media is empty or exceeds the import limits.")
        remaining -= len(data)
        ext, mime = ("mp4", "video/mp4") if video else (
            ("png", "image/png") if data.startswith(b"\x89PNG") else ("jpg", "image/jpeg"))
        uploads.append(SimpleUploadedFile(f"source-{index}.{ext}", data, mime))
    return uploads


@never_cache
@require_http_methods(["GET", "HEAD", "POST"])
def direct(request):
    if settings.PRODUCTION:
        raise Http404
    form = LinkForm(request.POST if request.method == "POST" else None)
    context = {"form": form}
    if form.is_valid():
        url = form.cleaned_data["url"]
        try:
            catalog = json.loads(Path(os.environ["C5_RESULT_FILE"]).read_text())
            item = catalog[url]
            files = assets(url, item["row"], item["store"])
            identity = (request.user.pk, url, item["job"])
            importing = request.POST.get("action") == "import"
            destination = SourceForm(dict(profile=request.POST.get("profile"), route=request.POST.get("route"),
                platform="instagram" if "instagram.com/" in url else "tiktok", url=url) if importing else None)
            context.update(destination=destination, url=url, count=len(files), videos=sum(v for _, v in files),
                           ticket=signing.dumps(identity, salt="direct"))
            if importing and destination.is_valid():
                if signing.loads(request.POST.get("ticket", ""), salt="direct", max_age=900) != list(identity):
                    raise signing.BadSignature
                import_files(request.user, download(files), destination, group_sizes=[len(files)])
                return redirect("sources")
        except signing.BadSignature:
            context["problem"] = "Review this link again before importing."
        except InvalidImage as exc:
            context["problem"] = str(exc)
        except (KeyError, ValueError, TypeError, OSError, subprocess.SubprocessError, StorageError, DatabaseError):
            context["problem"] = "No usable saved result or import unavailable. Check your sources or use manual import."
    return render(request, "direct.html", context)
