from django import forms
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from profiles.models import Profile
from .models import Source
from .sources import ModelChoice


class UsageForm(forms.Form):
    profile = ModelChoice(Profile.objects.filter(active=True), label="Model for this use")
    phase = forms.ChoiceField(choices=Source.Route.choices, label="Workflow phase")
    previous = forms.IntegerField(min_value=0, widget=forms.HiddenInput)
    confirm = forms.BooleanField(label="I intend to reuse this source.", required=False)


@never_cache
@require_http_methods(["GET", "HEAD", "POST"])
@transaction.atomic
def usage(request, pk):
    writing = request.method == "POST"
    sources = Source.objects.filter(cover=None, original__owner=request.user, original__state="ready")
    if writing:
        sources = sources.select_for_update()
    source = get_object_or_404(sources, pk=pk)
    slides = list(source.slides.select_related("original").order_by("position"))
    if any(s.original.owner_id != request.user.pk or s.original.state != "ready" for s in slides):
        from django.http import Http404
        raise Http404
    history = source.uses.select_related("profile")
    latest = history.first()
    count = latest.sequence if latest else 0
    form = UsageForm(request.POST if writing else None, initial={
        "profile": source.profile_id, "phase": source.route, "previous": count,
    })
    if not count:
        del form.fields["confirm"]
    status = 400 if writing else 200
    if form.is_valid():
        data = form.cleaned_data
        if data["previous"] != count:
            form.add_error(None, "History changed. Reopen the source before recording another use.")
            status = 409
        elif count and not data.get("confirm"):
            form.add_error("confirm", "Confirm intentional reuse to continue.")
        else:
            profile = get_object_or_404(Profile.objects.select_for_update(), pk=data["profile"].pk, active=True)
            source.uses.create(actor=request.user, profile=profile, model_name=profile.name,
                               phase=data["phase"], sequence=count+1, acknowledged=bool(count))
            return redirect(reverse("source_usage", args=[source.pk]) + "#history")
    return render(request, "usage.html", {
        "source": source, "slides": slides, "form": form, "history": history, "latest": latest,
    }, status=status)
