from hashlib import sha256

from django.conf import settings
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from .models import GenerationOutput
from .storage import StorageError, private_store
from .views import video_response


def visible_outputs(owner):
    rows = GenerationOutput.objects.select_related("spend", "generation").filter(
        owner=owner, spend__result="succeeded", content_type__in=["video/mp4", "image/png", "image/jpeg"])
    if (settings.PRODUCTION and not settings.SOFT_LAUNCH):
        return rows.none()
    return rows


def verified_output(row):
    data = private_store().read("media/" + row.pk.hex)
    if len(data) != row.byte_size or sha256(data).hexdigest() != row.sha256:
        raise StorageError
    return data


@never_cache
@require_GET
def preview(request, pk):
    row = get_object_or_404(visible_outputs(request.user), pk=pk)
    try:
        data = verified_output(row)
    except (StorageError, OSError):
        return HttpResponse(status=503)
    if row.content_type == "video/mp4":
        return video_response(request, data)
    return HttpResponse(data, content_type=row.content_type, headers={
        "Content-Security-Policy": "default-src 'none'; sandbox",
        "Cross-Origin-Resource-Policy": "same-origin",
    })
