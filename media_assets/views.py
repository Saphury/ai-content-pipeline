import re
from functools import lru_cache
from django.conf import settings
from django.http import Http404
from .videos import sample_clip
from io import BytesIO

from django.db import DatabaseError
from django.http import FileResponse, HttpResponse
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST, require_GET

from .images import InvalidImage, thumbnail
from .storage import StorageError
from .uploads import fetch_image, upload_image


@never_cache
@require_POST
def upload(request):
    try:
        if list(request.FILES) != ["image"] or len(request.FILES.getlist("image")) != 1:
            raise InvalidImage("Choose exactly one image.")
        upload_image(request.user, request.FILES.get("image"))
    except InvalidImage as exc:
        return render(request, "media_error.html", {"message": str(exc)}, status=400)
    except (DatabaseError, StorageError):
        return render(request, "media_error.html", {
            "message": "Save unconfirmed. Check your private images before retrying."
        }, status=503)
    return redirect("/settings/#private-media")


@never_cache
@require_GET
def retrieve(request, pk, download=False, profile_id=None, source=False):
    try:
        record, data = fetch_image(request.user, pk, download=download, profile_id=profile_id, source=source)
        if not download and source and record.content_type == "video/mp4":
            return video_response(request, data)

        if download:
            response = FileResponse(BytesIO(data), content_type=record.content_type,
                                    as_attachment=True, filename=record.filename)
        else:
            response = HttpResponse(thumbnail(data), content_type="image/png")
    except (StorageError, DatabaseError, ValueError, OSError):
        return HttpResponse("File unavailable. Check the stored copy.", status=503,
                            content_type="text/plain")
    response["Content-Security-Policy"] = "default-src 'none'; sandbox"
    response["Cross-Origin-Resource-Policy"] = "same-origin"
    return response


def video_response(request, data):
    size = len(data)
    headers = {"Accept-Ranges": "bytes", "Cross-Origin-Resource-Policy": "same-origin",
               "Content-Security-Policy": "default-src 'none'; sandbox"}
    value = request.headers.get("Range")
    if not value:
        return HttpResponse(data, content_type="video/mp4", headers=headers)
    match = re.fullmatch(r"bytes=(\d{0,12})-(\d{0,12})", value)
    if match and any(match.groups()):
        first, last = match.groups()
        start = int(first) if first else max(0, size - int(last))
        end = min(size - 1, int(last)) if first and last else size - 1
        if start <= end:
            headers["Content-Range"] = f"bytes {start}-{end}/{size}"
            return HttpResponse(data[start:end+1], status=206, content_type="video/mp4", headers=headers)
    return HttpResponse(status=416, headers={"Content-Range": f"bytes */{size}"})


cached_sample = lru_cache(maxsize=3)(sample_clip)


@never_cache
@require_GET
def video_sample(request):
    if settings.PRODUCTION:
        raise Http404
    color = request.GET.get("color", "blue")
    if color not in ("blue", "green", "orange"):
        raise Http404
    return HttpResponse(cached_sample(color), content_type="video/mp4")
