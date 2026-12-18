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
        upload_image(request.user, request.FILES.get("image"))
    except InvalidImage as exc:
        return render(request, "media_error.html", {"message": str(exc)}, status=400)
    except (DatabaseError, StorageError):
        return render(request, "media_error.html", {
            "message": "Save unconfirmed. Check your private images before retrying."
        }, status=503)
    return redirect("/#private-media")


@never_cache
@require_GET
def retrieve(request, pk, download=False, profile_id=None, source=False):
    try:
        record, data = fetch_image(request.user, pk, download=download, profile_id=profile_id, source=source)
        if download:
            response = FileResponse(BytesIO(data), content_type=record.content_type,
                                    as_attachment=True, filename=record.filename)
        else:
            response = HttpResponse(thumbnail(data), content_type="image/png")
    except (StorageError, DatabaseError, ValueError, OSError):
        return HttpResponse("Image unavailable. Check the stored copy.", status=503,
                            content_type="text/plain")
    response["Content-Security-Policy"] = "default-src 'none'; sandbox"
    response["Cross-Origin-Resource-Policy"] = "same-origin"
    return response
