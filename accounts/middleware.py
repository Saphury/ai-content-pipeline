from django.contrib.auth.middleware import LoginRequiredMiddleware
from django.core.exceptions import PermissionDenied


class OwnerRequiredMiddleware(LoginRequiredMiddleware):
    """Make every view private by default, including newly added routes."""

    redirect_field_name = None

    def process_view(self, request, view_func, view_args, view_kwargs):
        if not getattr(view_func, "login_required", True):
            return None
        if not request.user.is_authenticated:
            return self.handle_no_permission(request, view_func)
        if not (request.user.is_active and request.user.is_owner):
            raise PermissionDenied
        return None


class RailwayEdge:
    """Use only behind the Railway edge. Health probes need no user session."""
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        from ipaddress import ip_address
        from django.http import HttpResponseBadRequest

        if request.get_host() == "healthcheck.railway.app" and request.path != "/health/":
            return HttpResponseBadRequest()
        if request.path == "/login/" and request.method == "POST":
            try:
                request.META["REMOTE_ADDR"] = str(ip_address(request.headers.get("X-Real-IP", "")))
            except ValueError:
                return HttpResponseBadRequest()
        return self.get_response(request)


class SessionLimits:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        from django.conf import settings
        from django.contrib.auth import logout
        from django.utils import timezone

        if request.path != "/health/" and not request.path.startswith("/static/") and request.user.is_authenticated:
            now = int(timezone.now().timestamp())
            session = request.session
            if (now - session.get("started", 0) >= settings.SESSION_COOKIE_AGE
                    or now - session.get("active", 0) >= settings.SESSION_IDLE_SECONDS):
                logout(request)
            elif request.path == "/" or request.method == "POST" or request.path.endswith("/download/"):
                session["active"] = now
        return self.get_response(request)
