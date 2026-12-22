"""Development composition with optional explicit analysis."""
from .spending import BudgetExceeded
from . import analysis_request, job_queue, dispatch
from django.core.exceptions import ObjectDoesNotExist
from django.core.signing import BadSignature
import subprocess
from uuid import UUID

from django import forms
from django.conf import settings
from django.db.models import Count, Q
from django.http import Http404
from django.shortcuts import render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods
from django.views.decorators.debug import sensitive_post_parameters

from profiles.models import Pose, Profile, ReferenceVersion
from .assistance import observations, suggest
from .storage import StorageError
from .models import Source, GenerationJob
from .outputs import visible_outputs
from .output_options import Composition


class ModelChoice(forms.ModelChoiceField):
    def label_from_instance(self, obj):
        return f"{obj.code} · {obj.name}"


class SourceChoice(forms.ModelChoiceField):
    def label_from_instance(self, obj):
        group = f" · Carousel {obj.cover_id or obj.pk}, slide {obj.position}" if obj.cover_id or obj.children else ""
        kind = "Video" if obj.original.duration_ms else "Image"
        return f"#{obj.pk} · {obj.original.filename} · {kind} · {obj.profile.code}{group}"


class Inputs(forms.Form):
    model = ModelChoice(queryset=Profile.objects.filter(active=True), empty_label="Choose a model")
    source = SourceChoice(queryset=Source.objects.none(), empty_label="Choose a source")

    def __init__(self, data, owner, video):
        from config.workspace import portraits
        super().__init__(data)
        self.fields["model"].queryset = portraits(owner).filter(active=True)
        sources = Source.objects.filter(original__owner=owner, original__state="ready",
                                        route=Source.Route.GENERATE)
        if not video:
            sources = sources.filter(original__duration_ms=None)
        self.fields["source"].queryset = sources.select_related("profile", "original").annotate(
            children=Count("slides")).order_by("-original__created_at")


@sensitive_post_parameters("prompt", "instructions")
@never_cache
@require_http_methods(["GET", "HEAD", "POST"])
def workspace(request, video=False):
    if (settings.PRODUCTION and not settings.SOFT_LAUNCH):
        raise Http404
    reviewing = request.method == "POST"
    inputs = Inputs(request.GET if request.GET or reviewing else None, request.user, video)
    ctx = dict(inputs=inputs, video=video, engine="Wan 3.0" if video else "Nano Banana Pro")
    status = 200
    if inputs.is_valid():
        model = inputs.cleaned_data["model"]
        source = inputs.cleaned_data["source"]
        latest = ReferenceVersion.objects.filter(profile=model, original__owner=request.user,
            original__state="ready").order_by("pose", "-version").distinct("pose")
        labels = dict(Pose.choices)
        refs = [(str(r.pk), labels.get(r.pose, r.pose.removeprefix("extra:")), r) for r in latest]
        form = Composition(request.POST if reviewing else None, video=video, source=source, refs=refs)
        original = None
        if "variant" in request.GET:
            try:
                pk = UUID(request.GET["variant"])
            except ValueError:
                raise Http404
            original = visible_outputs(request.user).filter(
                pk=pk, generation__dry_run=False, generation__profile=model,
                generation__source=source, generation__snapshot__engine=ctx["engine"],
            ).first()
            if not original or original.generation.snapshot.get("sha256") != source.original.sha256:
                raise Http404
            snapshot = original.generation.snapshot
            form.initial.update({key: value for key, value in snapshot["inputs"].items()
                                 if key in form.fields})
            current = {(ref.pk, ref.version, ref.original.sha256) for _, _, ref in refs}
            retained = [str(r["id"]) for r in snapshot["references"]
                        if (r["id"], r["version"], r["sha256"]) in current]
            form.initial.update(prompt=original.prompt, references=retained, candidates=1)
            ctx.update(variant=True, missing_refs=len(retained) != len(snapshot["references"]))
        selected = form["references"].value() or []
        ctx.update(model=model, source=source, refs=refs, selected=selected, form=form,
                   used=(source.cover or source).uses.filter(workflow_id__isnull=False).exists())
        if source.cover_id or source.children:
            root = source.cover or source
            slides = list(Source.objects.filter(
                Q(pk=root.pk) | Q(cover_id=root.pk), original__owner=request.user,
                original__state="ready", route=Source.Route.GENERATE,
            ).select_related("original").order_by("position"))
            if (len(slides) == root.collection_size and
                    [s.position for s in slides] == list(range(1, root.collection_size + 1))):
                from .review import candidates
                saved = dict(candidates(request.user).filter(
                    generation__source__in=slides, generation__profile=model
                ).values_list("generation__source_id").annotate(count=Count("pk")).order_by())
                for slide in slides:
                    slide.results = saved.get(slide.pk, 0)
                ctx["slides"] = slides
            else:
                ctx["incomplete_carousel"] = True
        paid = reviewing and request.POST.get("action") == "analyze"
        assisting = paid or (reviewing and request.POST.get("action") == "assist")
        if assisting:
            form.fields["prompt"].required = False
        if form.is_valid():
            chosen = [label for key, label, _ in refs if key in selected]
            if assisting:
                try:
                    if paid:
                        facts, reused = analysis_request.analyze(
                            request.user, source.original, request.POST.get("ticket", ""))
                    else:
                        facts, reused = observations(request.user, source.original)
                    proposal = suggest(facts, form.cleaned_data, chosen, video, bool(source.original.duration_ms))
                    ctx.update(facts=facts, reused=reused, proposal=proposal)
                except (BadSignature, ObjectDoesNotExist, StorageError, OSError, ValueError, subprocess.SubprocessError):
                    form.add_error(None, "Source analysis unavailable. Try a manual prompt.")
                    status = 400
            else:
                snapshot = job_queue.snapshot_for(model, source, refs, form, ctx["engine"])
                if request.POST.get("action") == "generate":
                    try:
                        ctx["live_job"], ctx["created"] = dispatch.reserve(
                            source, model, snapshot, request.POST.get("live_ticket", ""), parent=original)
                    except BudgetExceeded as exc:
                        scope = "Kie.ai" if exc.provider else "application"
                        form.add_error(None, f"The {exc.period} {scope} limit would be exceeded. "
                                       "No candidates were submitted or charged.")
                        status = 400
                    except (BadSignature, ValueError):
                        form.add_error(None, "Generation blocked. Review the draft and spending limits.")
                        status = 400
                elif request.POST.get("action") == "queue":
                    try:
                        ctx["queued"], ctx["created"] = job_queue.enqueue(
                            source, model, snapshot, request.POST.get("review_ticket", ""))
                    except BadSignature:
                        form.add_error(None, "Draft changed or expired. Review it again.")
                        status = 400
                else:
                    if dispatch.enabled():
                        ctx["live_ticket"] = dispatch.signer(original).sign(dispatch.identity(snapshot))
                    ctx.update(review=form.cleaned_data, estimate=form.estimate(), chosen=chosen,
                               review_ticket=job_queue.ticket(snapshot))
        elif reviewing:
            status = 400
        ctx.update(analysis_request.offer(source.original))
    elif inputs.is_bound:
        status = 400
    jobs = GenerationJob.objects.all()
    outputs = visible_outputs(request.user)
    if "model" in ctx:
        jobs = jobs.filter(profile=model, source=source)
        outputs = outputs.filter(generation__profile=model, generation__source=source)
    ctx["recent_jobs"] = jobs.filter(
        source__original__owner=request.user, dry_run=True, snapshot__engine=ctx["engine"]
    ).order_by("-created_at")[:5]
    ctx["live_jobs"] = jobs.filter(
        source__original__owner=request.user, dry_run=False, snapshot__engine=ctx["engine"]
    ).annotate(saved=Count("generationoutput")).order_by("-created_at")[:10]
    ctx["outputs"] = outputs.filter(
        content_type__in=["video/mp4"] if video else ["image/png", "image/jpeg"]
    ).order_by("-spend__created_at")[:5]
    return render(request, "generation.html", ctx, status=status)
