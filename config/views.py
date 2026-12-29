from django.conf import settings
from django.contrib.auth.decorators import login_not_required
from django.db import DatabaseError, connection
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST, require_safe
from django.views.static import serve

from media_assets.uploads import ready_images
from media_assets.services import owner_check, save_check


# PostgreSQL can answer SELECT 1 before the first migration has run.
# Check the tables needed for sign-in and the dashboard without reading rows.
REQUIRED_TABLES = (
    "accounts_loginwindow", "accounts_user", "django_session",
    "media_assets_filerecord", "media_assets_source", "media_assets_sourceuse", "audit_auditevent",
    "profiles_profile", "profiles_profilechange", "profiles_referenceversion",
    "profiles_uploadprofile", "profiles_settingsevent",
    "profiles_referenceprofile", "profiles_referenceprofile_profiles",
)


def database_ready():
    try:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT bool_and(to_regclass(name) IS NOT NULL) "
                "FROM unnest(%s::text[]) AS required(name)",
                [list(REQUIRED_TABLES)],
            )
            return cursor.fetchone() == (True,)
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
    from .workspace import overview
    try:
        if database_ready():
            return render(request, "index.html", overview(request.user))
    except DatabaseError:
        pass
    return render(request, "index.html", {"unavailable": True}, status=503)


@never_cache
@require_safe
def system_settings(request):
    images = []
    try:
        ready = database_ready()
        event = owner_check(request.user) if ready else None
        if ready:
            images = list(ready_images(request.user))
    except DatabaseError:
        event, ready = None, False
    return render(
        request,
        "settings.html",
        {"limits": [("All providers", settings.DAILY_SPEND_USD, settings.MONTHLY_SPEND_USD),
                    ("Kie.ai", settings.KIE_DAILY_USD, settings.KIE_MONTHLY_USD),
                    ("Apify", settings.APIFY_DAILY_USD or settings.DAILY_SPEND_USD, settings.APIFY_MONTHLY_USD or settings.MONTHLY_SPEND_USD)],
         "r2": bool(getattr(settings,"PRIVATE_R2",None)), "analysis": settings.KIE_ANALYSIS_ENABLED,
         "generation": settings.KIE_GENERATION_ENABLED, "apify": settings.APIFY_ENABLED, "ready": ready, "checked": timezone.now(), "event": event, "images": images},
        status=200 if ready else 503,
    )


@login_not_required
@require_safe
def static_asset(request, path):
    return serve(request, path, document_root=settings.BASE_DIR / "static")


@require_POST
@never_cache
def save_record(request):
    try:
        save_check(request.user)
    except DatabaseError:
        return render(request, "save_error.html", status=503)
    return redirect("system_settings")
