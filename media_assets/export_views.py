from tempfile import TemporaryFile
from zipfile import ZipFile
from hashlib import sha256
from uuid import uuid5

from django import forms
from django.conf import settings
from django.core import signing
from django.db import transaction
from django.http import FileResponse, Http404, HttpResponse, HttpResponseRedirect
from django.shortcuts import get_object_or_404, render
from urllib.parse import urlencode
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_GET

from .direct_review import manifest, ordered, roots
from .models import MediaExport
from .review import candidates
from .storage import private_store, StorageError


class Framing(forms.Form):
    ratio = forms.ChoiceField(label="Aspect ratio", choices=[
        ("original", "Original"), ("9:16", "9:16"), ("4:5", "4:5"), ("1:1", "1:1"), ("16:9", "16:9")])
    framing = forms.ChoiceField(label="Framing", choices=[
        ("fit", "Fit with black padding"), ("crop", "Center crop")])

    def clean(self):
        values = super().clean()
        if values.get("ratio") == "original":
            values["framing"] = "fit"
        return values


def approved(owner, kind, pk, *, lock=False):
    if (settings.PRODUCTION and not settings.SOFT_LAUNCH) or not owner.is_active or not owner.is_owner:
        raise Http404
    if kind == "direct":
        rows = roots(owner)
        if lock:
            rows = rows.select_for_update(of=("self",))
        root = get_object_or_404(rows, decisions__pk=pk)
        decision = root.decisions.first()
        items = [root, *root.slides.select_related("original").order_by("position")]
        try:
            items = ordered(items, manifest(root, items, owner), decision.manifest)
        except ValueError:
            raise Http404
        if decision.profile_id != root.profile_id:
            raise Http404
        assets = [item.original for item in items]
        profile = root.profile
    elif kind == "candidate":
        rows = candidates(owner)
        if lock:
            rows = rows.select_for_update(of=("self",))
        output = get_object_or_404(rows, reviews__pk=pk)
        decision = output.reviews.first()
        assets = [output]
        profile = output.generation.profile
    else:
        raise Http404
    if not decision or decision.pk != pk or decision.decision != "approved" or decision.actor_id != owner.pk:
        raise Http404
    return profile, assets


def digest(owner, kind, pk, assets, options):
    values = ["v1", owner.pk, kind, pk, options["ratio"], options["framing"]]
    values.extend((str(asset.pk), asset.sha256) for asset in assets)
    return sha256(repr(values).encode()).hexdigest()


@never_cache
@require_http_methods(["GET", "POST"])
@transaction.atomic
def prepare_export(request, kind, pk):
    if pk > 2**63 - 1:
        raise Http404
    submit = request.method == "POST"
    profile, assets = approved(request.user, kind, pk, lock=submit)
    selector = {kind + "_id": pk, "owner": request.user}
    form = Framing((request.POST if submit else request.GET) or
                   ({} if submit else {"ratio": "original", "framing": "fit"}))
    if not form.is_valid():
        return HttpResponse("Invalid export settings.", status=400)
    options = form.cleaned_data
    identity = digest(request.user, kind, pk, assets, options)
    signer = signing.TimestampSigner(salt="export-preview")
    retry_signer = signing.TimestampSigner(salt="retry-export")
    if submit:
        if "retry" in request.POST:
            batch = get_object_or_404(MediaExport, fingerprint=identity, **selector)
            try:
                expected = f"{batch.pk}/{len(batch.failures)}"
                if retry_signer.unsign(request.POST["retry"], max_age=3600) != expected:
                    raise signing.BadSignature
            except signing.BadSignature:
                return HttpResponse("Refresh the export list before retrying.", status=409)
            changed = MediaExport.objects.filter(pk=batch.pk, status="failed",
                finished_at=batch.finished_at).update(status="queued", reason="", finished_at=None)
            if not changed:
                return HttpResponse("Export status changed. Refresh the list.", status=409)
            return HttpResponseRedirect(request.path + "?" + urlencode(options) + "#exports")
        try:
            if signer.unsign(request.POST.get("ticket", ""), max_age=3600) != identity:
                raise signing.BadSignature
        except signing.BadSignature:
            return HttpResponse("Refresh the preview before exporting.", status=409)
        MediaExport.objects.get_or_create(fingerprint=identity, defaults={**selector, **options})
        return HttpResponseRedirect(request.path + "?" + urlencode(options) + "#exports")
    batches = MediaExport.objects.filter(**selector)
    for batch in batches:
        if batch.status == "failed":
            batch.retry = retry_signer.sign(f"{batch.pk}/{len(batch.failures)}")
    return render(request, "export.html", dict(
        profile=profile, assets=assets, form=form, kind=kind, options=options,
        ratio=options["ratio"].replace(":", "/"), ticket=signer.sign(identity),
        batches=batches))


def approved_batch(owner, pk, *, lock=False):
    if (settings.PRODUCTION and not settings.SOFT_LAUNCH) or not owner.is_active or not owner.is_owner:
        raise Http404
    batch = get_object_or_404(MediaExport, pk=pk, owner=owner, status="ready")
    kind = "direct" if batch.direct_id else "candidate"
    decision_id = batch.direct_id or batch.candidate_id
    profile, assets = approved(owner, kind, decision_id, lock=lock)
    options = dict(ratio=batch.ratio, framing=batch.framing)
    if (batch.fingerprint != digest(owner, kind, decision_id, assets, options)
            or not isinstance(batch.files, list) or len(batch.files) != len(assets)):
        raise Http404
    for index, (file, asset) in enumerate(zip(batch.files, assets), 1):
        if (not isinstance(file, dict) or file.get("key") != "media/" + uuid5(batch.pk, str(index)).hex
                or file.get("original") != str(asset.pk) or file.get("original_sha256") != asset.sha256
                or file.get("mime") not in ("image/png", "image/jpeg", "video/mp4")):
            raise Http404
    return batch, profile


def verified_copy(file):
    data = private_store().read(file["key"])
    if len(data) != file.get("size") or sha256(data).hexdigest() != file.get("sha256"):
        raise StorageError
    return data


@never_cache
@require_GET
def download_export(request, pk, index):
    batch, _ = approved_batch(request.user, pk)
    if not 1 <= index <= len(batch.files):
        raise Http404
    file = batch.files[index - 1]
    try:
        data = verified_copy(file)
    except StorageError:
        return HttpResponse("Export unavailable.", status=503)
    preview = request.GET.get("preview") == "1"
    if preview and file["mime"] == "video/mp4":
        from .views import video_response
        return video_response(request, data)
    disposition = "inline" if preview else "attachment"
    suffix = {"image/png": "png", "image/jpeg": "jpg", "video/mp4": "mp4"}[file["mime"]]
    return HttpResponse(data, content_type=file["mime"], headers={
        "Content-Disposition": f'{disposition}; filename="export-{pk.hex[:10]}-{index:02d}.{suffix}"',
        "Content-Security-Policy": "default-src 'none'; sandbox",
        "Cross-Origin-Resource-Policy": "same-origin",
    })


@never_cache
@require_GET
def download_collection(request, pk):
    """Finish verification before sending any part of an ordered export."""
    batch, profile = approved_batch(request.user, pk)
    if not batch.direct_id or len(batch.files) < 2:
        raise Http404
    archive = TemporaryFile()
    try:
        with ZipFile(archive, "w") as bundle:
            for index, item in enumerate(batch.files, 1):
                suffix = {"image/png": "png", "image/jpeg": "jpg", "video/mp4": "mp4"}[item["mime"]]
                bundle.writestr(f"{index:02d}.{suffix}", verified_copy(item))
        approved_batch(request.user, pk)
        archive.seek(0)
        return FileResponse(archive, as_attachment=True, content_type="application/zip",
                            filename=f"{profile.code}-{pk.hex[:10]}.zip",
                            headers={"Cross-Origin-Resource-Policy": "same-origin"})
    except (StorageError, OSError):
        archive.close()
        return HttpResponse("Collection unavailable.", status=503)
    except Exception:
        archive.close()
        raise
