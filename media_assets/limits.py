import re

from django.http import HttpResponse
from django.utils.cache import add_never_cache_headers

from .storage import MAX_BYTES, MAX_REFERENCE_BYTES, MAX_VIDEO_BYTES


class UploadLimitMiddleware:
    """Bound the entire form before CSRF processing can parse multipart data."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.method == "POST":
            reference = re.fullmatch(
                r"/models/[1-9][0-9]{0,17}/references/", request.path_info
            )
            maximum = 65536
            if reference:
                maximum += MAX_REFERENCE_BYTES
            elif request.path_info == "/media/upload/":
                maximum += MAX_BYTES
            if request.path_info in ("/sources/", "/sources/upload/"):
                maximum = MAX_VIDEO_BYTES + 65536
            try:
                length = int(request.META.get("CONTENT_LENGTH") or 0)
            except ValueError:
                length = -1
            if length < 0 or length > maximum:
                response = HttpResponse("Upload too large. Check the file size limit.",
                                        status=413, content_type="text/plain")
                add_never_cache_headers(response)
                return response
        return self.get_response(request)
