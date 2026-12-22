from urllib.parse import urlsplit

from django import forms
from django.core.paginator import Paginator
from django.db import DatabaseError, transaction
from django.db.models import Prefetch
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from profiles.models import Profile
from .images import InvalidImage, inspect_upload
from .models import Source
from .storage import StorageError, private_store, MAX_VIDEO_BYTES
from .uploads import reserve_original, commit_originals
from .videos import inspect_video


class ModelChoice(forms.ModelChoiceField):
    def label_from_instance(self, obj):
        return f"{obj.code} · {obj.name}"


class SourceForm(forms.ModelForm):
    mode = forms.ChoiceField(label="Import as", required=False, choices=[
        ("separate", "Separate sources"), ("carousel", "One ordered carousel")])
    profile = ModelChoice(Profile.objects.filter(active=True), label="Destination model")
    url = forms.URLField(required=False, label="Source URL (optional)", assume_scheme="https",
                         max_length=500)

    class Meta:
        model = Source
        fields = ["profile", "route", "platform", "url"]
        labels = {"route": "Intended next step"}

    def clean_url(self):
        value = self.cleaned_data["url"]
        if value:
            parts = urlsplit(value)
            if parts.scheme not in ("https", "http") or parts.username is not None or parts.query or parts.fragment:
                raise forms.ValidationError("Use a public HTTP or HTTPS link without credentials, query or fragment.")
        return value


def import_files(owner, files, form, *, group_sizes=None, group_urls=None):
    carousel = form.cleaned_data["mode"] == "carousel"
    if not 1 <= len(files) <= 20 or (carousel and len(files) < 2):
        raise InvalidImage("Choose 1–20 files, or at least two for a carousel.")
    if sum(f.size for f in files) > MAX_VIDEO_BYTES:
        raise InvalidImage("Choose up to 25 MiB in total.")
    if group_sizes is None:
        group_sizes = [len(files)] if carousel else [1] * len(files)
    if sum(group_sizes) != len(files) or min(group_sizes) < 1:
        raise InvalidImage("Incomplete source group.")
    if group_urls is None:
        group_urls = [form.cleaned_data["url"]] * len(group_sizes)
    if len(group_urls) != len(group_sizes):
        raise InvalidImage("Missing source links.")
    links = iter(url for url, size in zip(group_urls, group_sizes) for _ in range(size))
    sizes = iter(group_sizes)
    positions = iter(i for size in group_sizes for i in range(1, size + 1))
    validated = []
    for upload in files:
        video = upload.name.lower().endswith(".mp4") or upload.content_type == "video/mp4"
        validated.append(inspect_video(upload) if video else inspect_upload(upload, source=True))

    store = private_store()
    reserved = []
    # Commit pending rows together before writing objects so interrupted writes remain recoverable.
    with transaction.atomic():
        for values in validated:
            pending, created = reserve_original(owner, *values)
            if not created:
                raise InvalidImage("A file is repeated or already saved. No files were imported.")
            reserved.append((pending, values[0]))

    cover = None
    position = 0

    def attach(record):
        nonlocal cover, position
        if not position and not Profile.objects.select_for_update().filter(
                pk=form.instance.profile_id, active=True).exists():
            raise InvalidImage("Choose an active model.")
        position = next(positions)
        if position == 1:
            cover = None
        item = Source.objects.create(original=record, cover=cover, position=position,
                                     collection_size=next(sizes) if position == 1 else 1,
                                     url=next(links), profile=form.cleaned_data["profile"],
                                     route=form.cleaned_data["route"], platform=form.cleaned_data["platform"])
        if position == 1:
            cover = item

    commit_originals(store, reserved, attach)


@never_cache
@require_http_methods(["GET", "HEAD", "POST"])
def sources(request):
    writing = request.method == "POST"
    form = SourceForm(request.POST if writing else None, initial={"platform": "manual"})
    status = 400 if writing else 200
    if form.is_valid():
        try:
            if list(request.FILES) != ["image"]:
                raise InvalidImage("Choose images or videos.")
            import_files(request.user, request.FILES.getlist("image"), form)
        except InvalidImage as exc:
            form.add_error(None, str(exc))
        except (DatabaseError, StorageError):
            form.add_error(None, "Import unconfirmed. Check recent imports before retrying.")
            status = 503
        else:
            return redirect("sources")
    items = Source.objects.filter(original__owner=request.user, original__state="ready").select_related(
        "original", "profile").order_by("-original__created_at", "-pk")
    items = items.filter(cover=None).prefetch_related("uses__profile",
        Prefetch("slides", queryset=items.order_by("position"), to_attr="ordered_slides"))
    return render(request, "sources.html", {
        "upload": writing or request.path == "/sources/upload/",
        "form": form, "page": Paginator(items, 12).get_page(request.GET.get("page")),
    }, status=status)
