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
