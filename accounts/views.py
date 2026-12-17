from django.conf import settings
from datetime import timedelta
from math import ceil

from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_not_required
from django.contrib.auth.forms import AuthenticationForm
from django.db import transaction
from django.shortcuts import redirect, render
from django.utils import timezone
from django.utils.crypto import salted_hmac
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters, sensitive_variables
from django.views.decorators.http import require_http_methods, require_POST

from .models import LoginWindow

WINDOW = timedelta(minutes=5)
MAX_FAILURES = 5


@sensitive_variables()
@transaction.atomic
def authenticate_owner(request):
    # Only trust the actual peer. Do not accept client-supplied forwarding headers.
    key = salted_hmac("login", request.META.get("REMOTE_ADDR", ""), algorithm="sha256").hexdigest()
    now = timezone.now()
    LoginWindow.objects.filter(expires_at__lte=now).delete()
    counter, _ = LoginWindow.objects.select_for_update().get_or_create(
        source=key, defaults={"expires_at": now + WINDOW}
    )
    if counter.failures >= MAX_FAILURES:
        return None, max(1, ceil((counter.expires_at - now).total_seconds()))

    form = AuthenticationForm(request, data=request.POST)
    if form.is_valid() and form.get_user().is_owner:
        counter.delete()
        return form.get_user(), 0
    counter.failures += 1
    counter.save(update_fields=["failures"])
    return None, 0


@login_not_required
@sensitive_post_parameters()
@never_cache
@require_http_methods(["GET", "POST", "HEAD"])
def sign_in(request):
    if request.user.is_authenticated and request.user.is_owner:
        return redirect("index")

    error = None
    retry = 0
    if request.method == "POST":
        user, retry = authenticate_owner(request)
        if user:
            login(request, user)
            if settings.PRODUCTION:
                now = int(timezone.now().timestamp())
                request.session.update({"started": now, "active": now})
            return redirect("index")
        error = (
            "Too many attempts. Please wait five minutes before trying again."
            if retry else "Sign-in failed. Check your username and password."
        )
    response = render(request, "login.html", {"error": error}, status=429 if retry else 200)
    if retry:
        response["Retry-After"] = str(retry)
    return response


@never_cache
@require_POST
def sign_out(request):
    logout(request)
    return redirect("login")


@never_cache
def csrf_failure(request, reason=""):
    return render(request, "csrf_error.html", status=403)
