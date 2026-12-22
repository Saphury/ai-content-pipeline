from uuid import UUID, uuid5

from django.conf import settings
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import OuterRef, Prefetch, Subquery, Value
from django.db.models.functions import Coalesce
from django.http import Http404, HttpResponse, HttpResponseRedirect
from django.shortcuts import get_object_or_404, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from profiles.models import Profile
from .models import CandidateReview, GenerationJob, SpendEntry
from .outputs import visible_outputs, verified_output
from .storage import StorageError
from .direct_review import direct_page, decide_direct, roots


def candidates(owner):
    return visible_outputs(owner).filter(generation__dry_run=False,
                                         generation__source__original__owner=owner)


@transaction.atomic
def decide(request):
    try:
        pk = UUID(request.POST.get("output", ""))
    except ValueError:
        raise Http404
    decision = request.POST.get("decision")
    if decision not in CandidateReview.Decision.values:
        return HttpResponse("Invalid decision.", status=400)
    output = get_object_or_404(candidates(request.user).select_for_update(of=("self",)), pk=pk)
    last = output.reviews.first()
    current = last.decision if last else "pending"
    if current != decision:
        if request.POST.get("revision") != str(last.pk if last else 0):
            return HttpResponse("This decision changed. Refresh history before reviewing again.", status=409)
        if decision == "approved":
            if not output.generation.profile.active:
                return HttpResponse("Activate the destination model before approval.", status=409)
            try:
                verified_output(output)
            except (StorageError, OSError):
                return HttpResponse("Candidate unavailable. Nothing was approved.", status=503)
        output.reviews.create(actor=request.user, decision=decision)
    return HttpResponseRedirect(request.get_full_path() + "#job-" + str(output.generation_id))


@never_cache
@require_http_methods(["GET", "HEAD", "POST"])
def history(request, unified=False, library=False):
    if (settings.PRODUCTION and not settings.SOFT_LAUNCH) or not request.user.is_owner:
        raise Http404
    if request.method == "POST":
        if unified and "direct" in request.POST:
            return decide_direct(request)
        return decide(request)
    jobs = GenerationJob.objects.filter(dry_run=False, source__original__owner=request.user)
    profiles = Profile.objects.filter(pk__in=jobs.values("profile_id"))
    kind = request.GET.get("kind", "") if unified else "generated"
    if unified:
        profiles = profiles | Profile.objects.filter(pk__in=roots(request.user).values("profile_id"))
    if kind == "direct":
        jobs = jobs.none()
    model = request.GET.get("model", "")
    job_id = request.GET.get("job", "").strip()
    status = "approved" if library else request.GET.get("status", "")
    if model:
        if model.isascii() and model.isdigit() and len(model) <= 18:
            jobs = jobs.filter(profile_id=int(model))
        else:
            jobs = jobs.none()
    if job_id:
        try:
            jobs = jobs.filter(pk=UUID(job_id))
        except ValueError:
            jobs = jobs.none()
    rows = candidates(request.user).prefetch_related("reviews")
    media = request.GET.get("media", "")
    if media in ("photo", "video"):
        rows = rows.filter(duration_ms__isnull=media == "photo")
        jobs = jobs.filter(pk__in=rows.values("generation_id"))
    if status:
        latest = CandidateReview.objects.filter(output=OuterRef("pk")).values("decision")[:1]
        rows = rows.annotate(current=Coalesce(Subquery(latest), Value("pending"))).filter(current=status)
        jobs = jobs.filter(pk__in=rows.values("generation_id"))
    jobs = jobs.select_related("profile", "source__original").prefetch_related(
        Prefetch("generationoutput_set", queryset=rows, to_attr="outputs")).order_by("-created_at", "pk")
    page = Paginator(jobs, 8).get_page(request.GET.get("page"))
    keys = []
    for job in page:
        ids = [uuid5(job.pk, str(i)) for i in range(job.snapshot["inputs"]["candidates"])]
        keys.extend(ids)
        job.outputs = sorted((row for row in job.outputs if row.pk in ids), key=lambda row: ids.index(row.pk))
        for output in job.outputs:
            output.number = ids.index(output.pk) + 1
            output.latest = output.reviews.first()
        job.keys = ids
    costs = SpendEntry.objects.in_bulk(keys)
    for job in page:
        amounts = [costs[key].actual if key in costs else None for key in job.keys]
        job.actual = sum(amounts) if None not in amounts else None
    query = request.GET.copy()
    query.pop("page", None)
    direct = direct_page(request, model, status) if kind != "generated" and not job_id else None
    if library:
        from .models import MediaExport
        for field, objects in (("candidate_id", [out for job in page for out in job.outputs]),
                               ("direct_id", direct or [])):
            targets = {obj.latest.pk: obj for obj in objects if obj.latest}
            exports = MediaExport.objects.filter(owner=request.user, **{field+"__in": targets})
            for batch in exports.order_by(field, "-created_at").distinct(field):
                targets[getattr(batch, field)].export = batch
    direct_query = request.GET.copy()
    direct_query.pop("direct_page", None)
    return render(request, "history.html", dict(page=page, media=media, query=query.urlencode(), profiles=profiles,
        unified=unified, library=library, direct=direct, kind=kind, direct_query=direct_query.urlencode(),
        model=model, job_id=job_id, status=status, choices=CandidateReview.Decision.choices))


@never_cache
@require_http_methods(["GET", "HEAD"])
def variants(request, source_id):
    rows = candidates(request.user).filter(generation__source_id=source_id)
    latest = CandidateReview.objects.filter(output=OuterRef("pk")).values("decision")[:1]
    rows = rows.annotate(current=Coalesce(Subquery(latest), Value("pending"))).select_related(
        "generation__profile", "generation__source__original", "spend").order_by("-created_at", "pk")
    if not rows.exists():
        raise Http404
    approved = request.GET.get("approved") == "1"
    if approved:
        rows = rows.filter(current="approved")
    page = Paginator(rows, 8).get_page(request.GET.get("page"))
    return render(request, "variants.html", dict(source_id=source_id, approved=approved, page=page))
