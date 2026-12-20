"""D1 local composition only. No provider, job, storage write or usage event."""
from django import forms
from django.conf import settings
from django.db.models import Count
from django.http import Http404
from django.shortcuts import render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods
from django.views.decorators.debug import sensitive_post_parameters

from profiles.models import Pose, Profile, ReferenceVersion
from .models import Source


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
        super().__init__(data)
        sources = Source.objects.filter(original__owner=owner, original__state="ready",
                                        route=Source.Route.GENERATE)
        if not video:
            sources = sources.filter(original__duration_ms=None)
        self.fields["source"].queryset = sources.select_related("profile", "original").annotate(
            children=Count("slides")).order_by("-original__created_at")


class Composition(forms.Form):
    references = forms.MultipleChoiceField(required=False)
    prompt = forms.CharField(max_length=10000, label="Manual prompt", widget=forms.Textarea(attrs={"rows": 5}))
    instructions = forms.CharField(required=False, max_length=3000, label="Creative instructions (optional)",
                                   widget=forms.Textarea(attrs={"rows": 3}))


@sensitive_post_parameters("prompt", "instructions")
@never_cache
@require_http_methods(["GET", "HEAD", "POST"])
def workspace(request, video=False):
    if settings.PRODUCTION:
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
        keys = [key for key, _, _ in refs]
        form = Composition(request.POST if reviewing else None, initial={"references": keys})
        form.fields["references"].choices = [(key, label) for key, label, _ in refs]
        selected = form["references"].value() or []
        ctx.update(model=model, source=source, refs=refs, selected=selected, form=form,
                   used=(source.cover or source).uses.filter(workflow_id__isnull=False).exists())
        if form.is_valid():
            ctx.update(review=form.cleaned_data, chosen=[label for key, label, _ in refs if key in selected])
        elif reviewing:
            status = 400
    elif inputs.is_bound:
        status = 400
    return render(request, "generation.html", ctx, status=status)
