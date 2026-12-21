"""Owner-only import from reconciled Apify runs."""
from io import BytesIO
from uuid import uuid4

from PIL import Image, ImageOps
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
from django.http import Http404, HttpResponse
from django.core.cache import cache
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from . import apify_access
from .apify_probe import NoRedirect
from .images import InvalidImage
from .live_links import retrieve_link
from .spending import SpendBlocked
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
        raise forms.ValidationError("Use a direct post link. For individual Stories use manual import. No account lookup was made.")


def tiktok_image(link):
    parsed = urlsplit(link)
    if parsed.scheme != "https" or not re.fullmatch(
            r"[a-zA-Z0-9.-]+\.tiktokcdn(?:-us|-eu)?\.com", parsed.netloc):
        raise ValueError
    return link


def assets(url, row, store):
    key = url.rstrip("/").split("/")[-1]
    if url.startswith("https://www.tiktok.com/"):
        source = LinkForm({"url": row.get("webVideoUrl")})
        if not source.is_valid() or str(row["id"]) != key:
            raise ValueError
        returned = source.cleaned_data["url"]
        if "/photo/" in url:
            # The actor also reports slideshow permalinks using /video/.
            if not row.get("isSlideshow") or returned.replace("/video/", "/photo/") != url:
                raise ValueError
            slides = row["slideshowImageLinks"]
            if not isinstance(slides, list) or not 1 <= len(slides) <= 20:
                raise InvalidImage("Use manual import for slideshows outside the 1–20 image limit.")
            return [(tiktok_image(slide["tiktokLink"]), False) for slide in slides]
        if (returned != url or row.get("isSlideshow") or len(row["mediaUrls"]) != 1
                or not re.fullmatch("[a-zA-Z0-9]{1,64}", store)):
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
    if not 1 <= len(parts) <= 20:
        raise ValueError
    files = []
    for part in parts:
        video = {"Image": False, "Video": True}[part["type"]]
        link = part["videoUrl" if video else "displayUrl"]
        instagram_media(link)
        files.append((link, video))
    return files


def instagram_media(link):
    parsed = urlsplit(link)
    if parsed.scheme != "https" or not re.fullmatch(r"[a-zA-Z0-9.-]+\.(cdninstagram\.com|fbcdn\.net)", parsed.netloc):
        raise ValueError
    return link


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


def staged(url):
    if settings.PRODUCTION:
        return None
    snapshot = os.environ.get("C5_RESULT_FILE")
    catalog = json.loads(Path(snapshot).read_text()) if snapshot else {}
    item = catalog.get(url)
    if not item and url.startswith("https://www.instagram.com/"):
        alternate = url.replace("/reel/", "/p/") if "/reel/" in url else url.replace("/p/", "/reel/")
        item = catalog.get(alternate)
    return item


@never_cache
@require_http_methods(["GET", "HEAD", "POST"])
def direct(request):
    if apify_access.disabled():
        raise Http404
    form = LinkForm(request.POST if request.method == "POST" else None)
    context = {"form": form}
    raw = request.POST.get("url", "").strip()
    match = re.fullmatch(r"https://(?:www\.)?instagram\.com/stories/highlights/([1-9][0-9]{0,29})/?(?:[?#].*)?", raw)
    if match and len(raw) <= 500:
        from .highlights import live
        url = f"https://www.instagram.com/stories/highlights/{match[1]}/"
        context.update(form=LinkForm(initial={"url": url}), direct_url=url)
        return live(request, context, direct_id=match[1]) or render(request, "direct.html", context)
    if form.is_valid():
        url = form.cleaned_data["url"]
        try:
            item = staged(url)
            if not item:
                item = retrieve_link(request, url, context)
                if not item:
                    return render(request, "direct.html", context)
            context["cost"] = item.get("cost")
            files = assets(url, item["row"], item["store"])
            identity = (request.user.pk, url, item["job"])
            importing = request.POST.get("action") == "import"
            destination = SourceForm(dict(profile=request.POST.get("profile"), route=request.POST.get("route"),
                platform="instagram" if "instagram.com/" in url else "tiktok", url=url) if importing else None)
            context.update(destination=destination, url=url, count=len(files), videos=sum(v for _, v in files),
                           ticket=signing.dumps(identity, salt="direct"))
            row = item["row"]
            poster = row.get("displayUrl") if row.get("type") == "Video" else None
            if url.startswith("https://www.tiktok.com/"):
                poster = files[0][0] if not files[0][1] else (row.get("videoMeta") or {}).get("coverUrl")
            if poster:
                preview = uuid4()
                cache.set(f"cover:{request.user.pk}:{preview}", (url, poster), 900)
                context["cover"] = preview
            if importing and destination.is_valid():
                if signing.loads(request.POST.get("ticket", ""), salt="direct", max_age=900) != list(identity):
                    raise signing.BadSignature
                import_files(request.user, download(files), destination, group_sizes=[len(files)])
                return redirect("sources")
        except SpendBlocked as exc:
            context["problem"] = str(exc)
        except signing.BadSignature:
            context["problem"] = "Review this link again before importing."
        except InvalidImage as exc:
            context["problem"] = str(exc)
        except (KeyError, ValueError, TypeError, OSError, subprocess.SubprocessError, StorageError, DatabaseError):
            context["problem"] = "Could not verify or download this result. Check the link again or use manual import."
    return render(request, "direct.html", context)


@never_cache
@require_http_methods(["GET"])
def cover(request, key):
    saved = cache.get(f"cover:{request.user.pk}:{key}")
    if apify_access.disabled() or not saved:
        raise Http404
    url, link = saved
    try:
        if url.startswith("https://www.tiktok.com/"):
            upload, = download([(tiktok_image(link), False)])
        else:
            row = dict(type="Image", shortCode=url.rstrip("/").split("/")[-1], displayUrl=link)
            photo_url = url.replace("/reel/", "/p/")
            upload, = download(assets(photo_url, row, ""))
        with Image.open(upload, formats=["JPEG", "PNG"]) as image:
            if max(image.size) > 6000 or image.width * image.height > 24000000:
                raise Http404
            image.thumbnail((360, 480))
            output = BytesIO()
            ImageOps.exif_transpose(image).convert("RGB").save(output, "JPEG")
        return HttpResponse(output.getvalue(), content_type="image/jpeg")
    except (OSError, ValueError, SyntaxError, InvalidImage, Image.DecompressionBombError):
        raise Http404 from None
