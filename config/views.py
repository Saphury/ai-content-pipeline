from django.conf import settings
from django.contrib.auth.decorators import login_not_required
from django.db import DatabaseError, connection
from django.http import JsonResponse
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe
from django.views.static import serve


def database_ready():
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            return cursor.fetchone() == (1,)
    except DatabaseError:
        return False


@login_not_required
@require_safe
@never_cache
def health(request):
    if database_ready():
        return JsonResponse({"status": "ok"})
    return JsonResponse({"status": "unavailable"}, status=503)


@require_safe
@never_cache
def index(request):
    ready = database_ready()
    return render(
        request,
        "index.html",
        {"ready": ready, "checked": timezone.now()},
        status=200 if ready else 503,
    )


@login_not_required
@require_safe
def static_asset(request, path):
    return serve(request, path, document_root=settings.BASE_DIR / "static")
