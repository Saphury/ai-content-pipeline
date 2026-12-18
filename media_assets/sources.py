from urllib.parse import urlsplit

from django import forms
from django.core.paginator import Paginator
from django.db import DatabaseError
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from profiles.models import Profile
from .images import InvalidImage
from .models import Source
from .storage import StorageError
from .uploads import save_original, upload_image
from .videos import inspect_video


class ModelChoice(forms.ModelChoiceField):
    def label_from_instance(self, obj):
        return f"{obj.code} · {obj.name}"


class SourceForm(forms.ModelForm):
    profile = ModelChoice(Profile.objects.filter(active=True), label="Destination model")
    url = forms.URLField(required=False, label="Source URL (optional)", assume_scheme="https",
                         max_length=500)
    authorized = forms.BooleanField(label="I have permission to use this file for the selected purpose.")

    class Meta:
        model = Source
        fields = ["profile", "route", "platform", "url", "attribution", "rights"]
        labels = {"route": "Intended next step", "attribution": "Credit or permission notes (optional)",
                  "rights": "Usage rights"}

    def clean_url(self):
        value = self.cleaned_data["url"]
        if value:
            parts = urlsplit(value)
            if parts.scheme not in ("https", "http") or parts.username is not None or parts.query or parts.fragment:
                raise forms.ValidationError("Use a public HTTP or HTTPS link without credentials, query or fragment.")
        return value


@never_cache
@require_http_methods(["GET", "HEAD", "POST"])
def sources(request):
    writing = request.method == "POST"
    form = SourceForm(request.POST if writing else None, initial={"platform": "manual"})
    status = 400 if writing else 200
    if form.is_valid():
        def attach(record):
            if not Profile.objects.select_for_update().filter(pk=form.instance.profile_id, active=True).exists():
                raise InvalidImage("Choose an active model.")
            form.instance.original = record
            form.save()

        try:
            if list(request.FILES) != ["image"] or len(request.FILES.getlist("image")) != 1:
                raise InvalidImage("Choose one image or video.")
            upload = request.FILES["image"]
            if upload.name.lower().endswith(".mp4") or upload.content_type == "video/mp4":
                save_original(request.user, *inspect_video(upload), attach_record=attach)
            else:
                upload_image(request.user, upload, attach_record=attach)
        except InvalidImage as exc:
            form.add_error(None, str(exc))
        except (DatabaseError, StorageError):
            form.add_error(None, "Import unconfirmed. Check recent imports before retrying.")
            status = 503
        else:
            return redirect("sources")
    items = Source.objects.filter(original__owner=request.user, original__state="ready").select_related(
        "original", "profile").order_by("-original__created_at", "-pk")
    return render(request, "sources.html", {
        "form": form, "page": Paginator(items, 12).get_page(request.GET.get("page")),
    }, status=status)
