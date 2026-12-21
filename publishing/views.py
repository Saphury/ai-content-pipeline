from datetime import datetime
from hashlib import sha256

from django import forms
from django.conf import settings
from django.core import signing
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.http import Http404, HttpResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods

from media_assets.export_views import approved_batch, verified_copy
from media_assets.storage import StorageError
from .models import Caption, Draft
from .preflight import FORMATS, NotReady, future_instant, instagram_options


class DraftForm(forms.Form):
    kind = forms.ChoiceField(label="Instagram format")
    caption = forms.CharField(required=False, max_length=2200, widget=forms.Textarea(attrs={"rows": 4}))
    disclosure = forms.ChoiceField(label="Does the media include AI generation?",
                                   choices=[("", "Choose"), ("yes", "Yes"), ("no", "No")])
    proposed_at = forms.CharField(label="Proposed Eastern time (optional)", required=False,
                                  widget=forms.TextInput(attrs={"type": "datetime-local"}))

    def __init__(self, data, batch):
        super().__init__(data)
        self.batch = batch
        if len(batch.files) > 1:
            formats = ["carousel"]
        elif batch.files[0]["mime"] == "video/mp4":
            formats = ["reel", "story", "trial"]
        else:
            formats = ["photo", "story"]
        self.fields["kind"].choices = [(key, FORMATS[key]) for key in formats]
        if batch.candidate_id:
            self.fields["disclosure"].initial = "yes"
            self.fields["disclosure"].disabled = True

    def clean_proposed_at(self):
        raw = self.cleaned_data["proposed_at"]
        if not raw:
            return None
        try:
            wall = datetime.strptime(raw, "%Y-%m-%dT%H:%M")
        except ValueError:
            raise forms.ValidationError("Enter a date and time.") from None
        try:
            return future_instant(wall, timezone.now())
        except NotReady as exc:
            raise forms.ValidationError(str(exc)) from None

    def clean(self):
        values = super().clean()
        if not self.errors:
            values["disclosure"] = values["disclosure"] == "yes"
            try:
                # Validate format shape only. Live eligibility is unknown.
                instagram_options(values["kind"], self.batch.files, values["caption"], values["disclosure"],
                                  generated=bool(self.batch.candidate_id), eligible=FORMATS)
            except NotReady as exc:
                raise forms.ValidationError(str(exc)) from None
        return values


@never_cache
@require_http_methods(["GET", "POST"])
@transaction.atomic
def compose(request, pk):
    if settings.PRODUCTION or not request.user.is_owner:
        raise Http404
    submit = request.method == "POST"
    batch, profile = approved_batch(request.user, pk, lock=submit)
    if not profile.active:
        raise Http404
    identity = [batch.fingerprint, profile.pk, [file["sha256"] for file in batch.files]]
    form = DraftForm(request.POST if submit else None, batch)
    if submit:
        try:
            if signing.loads(request.POST.get("ticket", ""), salt="draft", max_age=3600) != identity:
                raise signing.BadSignature
        except signing.BadSignature:
            return HttpResponse("Refresh the approved media before continuing.", status=409)
        if form.is_valid():
            try:
                for file in batch.files:
                    verified_copy(file)
            except StorageError:
                return HttpResponse("Export unavailable. No draft saved.", status=503)
            values = form.cleaned_data
            key = sha256(repr((identity, sorted(values.items()))).encode()).hexdigest()
            Draft.objects.get_or_create(fingerprint=key, defaults=dict(
                owner=request.user, batch=batch, profile=profile, **values))
            return redirect("drafts")
    captions = Caption.objects.filter(owner=request.user, archived=False).filter(
        Q(profile=profile) | Q(profile=None))
    return render(request, "compose.html", dict(form=form, batch=batch, profile=profile,
        captions=captions, bodies={row.pk: row.body for row in captions},
        ticket=signing.dumps(identity, salt="draft")))


@never_cache
@require_GET
def drafts(request):
    if settings.PRODUCTION or not request.user.is_owner:
        raise Http404
    rows = Draft.objects.filter(owner=request.user).select_related("profile")
    page = Paginator(rows, 12).get_page(request.GET.get("page"))
    for row in page:
        row.label = FORMATS.get(row.kind)
        try:
            _, profile = approved_batch(request.user, row.batch_id)
            row.available = profile.active and profile.pk == row.profile_id
        except Http404:
            row.available = False
    return render(request, "drafts.html", dict(page=page))
