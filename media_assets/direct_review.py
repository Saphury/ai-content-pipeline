from uuid import uuid5

from django.core import signing
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import OuterRef, Prefetch, Subquery, Value
from django.db.models.functions import Coalesce
from django.http import Http404, HttpResponse, HttpResponseRedirect
from django.shortcuts import get_object_or_404

from .models import CandidateReview, DirectReview, Source
from .storage import StorageError, private_store
from .uploads import verified_bytes


def roots(owner):
    return Source.objects.filter(cover=None, original__owner=owner, route=Source.Route.REVIEW,
                                 original__state="ready").select_related("original", "profile")


def manifest(root, items, owner):
    if not 1 <= len(items) <= 20 or len(items) != root.collection_size:
        raise ValueError
    result = []
    for i, item in enumerate(items, 1):
        record = item.original
        if (item.position != i or item.route != Source.Route.REVIEW or item.profile_id != root.profile_id
                or record.owner_id != owner.pk or record.state != "ready"):
            raise ValueError
        result.append([item.pk, str(record.pk), record.sha256])
    return result


def ordered(items, files, stored):
    by_id = {item.pk: item for item in items}
    if (not isinstance(stored, list) or len(stored) != len(files)
            or any(row not in stored for row in files)):
        raise ValueError
    return [by_id[row[0]] for row in stored]


def identity(root, files, latest):
    return [root.pk, root.profile_id, files, latest.pk if latest else 0]


def direct_page(request, model, status):
    rows = roots(request.user)
    if request.GET.get("media") in ("photo", "video"):
        rows = rows.filter(original__duration_ms__isnull=request.GET["media"] == "photo")
    if model:
        rows = rows.filter(profile_id=int(model)) if model.isascii() and model.isdigit() and len(model) <= 18 else rows.none()
    if status:
        last = DirectReview.objects.filter(source=OuterRef("pk")).values("decision")[:1]
        rows = rows.annotate(current=Coalesce(Subquery(last), Value("pending"))).filter(current=status)
    slides = Source.objects.select_related("original").order_by("position")
    rows = rows.prefetch_related("decisions", Prefetch("slides", queryset=slides, to_attr="ordered"))
    page = Paginator(rows.order_by("-original__created_at", "-pk"), 6).get_page(request.GET.get("direct_page"))
    for root in page:
        root.items = [root, *root.ordered]
        root.latest = root.decisions.first()
        try:
            files = manifest(root, root.items, request.user)
            if root.latest:
                root.items = ordered(root.items, files, root.latest.manifest)
        except ValueError:
            root.items = []
            continue
        root.ticket = signing.dumps(identity(root, files, root.latest), salt="direct-review")
    return page


@transaction.atomic
def decide_direct(request):
    try:
        snapshot = signing.loads(request.POST.get("direct", ""), salt="direct-review", max_age=3600)
    except signing.BadSignature:
        return HttpResponse("Review expired. Refresh the gallery.", status=409)
    decision = request.POST.get("decision")
    if decision not in CandidateReview.Decision.values:
        return HttpResponse("Invalid decision.", status=400)
    root = get_object_or_404(roots(request.user).select_for_update(), pk=snapshot[0])
    items = [root, *root.slides.select_related("original").select_for_update().order_by("position")]
    try:
        files = manifest(root, items, request.user)
    except ValueError:
        raise Http404
    latest = root.decisions.first()
    current = identity(root, files, latest)
    order = request.POST.getlist("order")
    if order:
        entries = {str(row[0]): row for row in files}
        if len(order) != len(files) or set(order) != entries.keys():
            return HttpResponse("Include each slide exactly once.", status=400)
        files = [entries[key] for key in order]
    elif latest:
        try:
            ordered(items, files, latest.manifest)
        except ValueError:
            raise Http404
        files = latest.manifest
    if latest and latest.decision == "approved" and files != latest.manifest:
        return HttpResponse("Reset approval before changing order.", status=409)
    back = HttpResponseRedirect(request.get_full_path() + "#direct-" + str(root.pk))
    if latest and latest.decision == decision and latest.manifest == files and latest.profile_id == root.profile_id:
        return back
    if snapshot != current:
        return HttpResponse("Collection or decision changed. Refresh before reviewing.", status=409)
    if decision == "approved":
        if not root.profile.active:
            return HttpResponse("Activate the destination model before approval.", status=409)
        try:
            store = private_store()
            for item in items:
                verified_bytes(store, item.original)
        except (StorageError, OSError):
            return HttpResponse("An original is unavailable. Nothing was approved.", status=503)
        previous = root.uses.first()
        workflow = uuid5(root.original_id, f"direct-review/{root.profile_id}")
        root.uses.get_or_create(workflow_id=workflow, defaults=dict(actor=request.user, profile=root.profile,
            phase=Source.Route.REVIEW, model_name=root.profile.name, sequence=previous.sequence+1 if previous else 1))
    root.decisions.create(actor=request.user, profile=root.profile, decision=decision, manifest=files)
    return back
