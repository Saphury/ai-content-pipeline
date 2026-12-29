"""Owner-only creator bookmarks. No publishing or external requests."""
import re

from django import forms
from django.db import IntegrityError, transaction
from django.http import Http404, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from .models import Profile, ReferenceProfile


class ModelChoices(forms.ModelMultipleChoiceField):
    def label_from_instance(self, obj):
        return f"{obj.code} · {obj.name}"


class AccountForm(forms.Form):
    name = forms.CharField(label="Creator name (optional)", required=False, max_length=100)
    instagram = forms.CharField(label="Instagram username or profile URL", required=False, max_length=500)
    tiktok = forms.CharField(label="TikTok username or profile URL", required=False, max_length=500)
    profiles = ModelChoices(
        queryset=Profile.objects.all(), required=False, widget=forms.CheckboxSelectMultiple,
        label="Models (optional)",
    )

    def clean(self):
        data = super().clean()
        if not self.errors and not (data["instagram"] or data["tiktok"]):
            raise forms.ValidationError("Enter at least one Instagram or TikTok account.")
        for network in ("instagram", "tiktok"):
            if not data.get(network):
                continue
            tik = network == "tiktok"
            host = r"tiktok\.com/@" if tik else r"instagram\.com/"
            handle = r"[a-z0-9_][a-z0-9_.]{0,23}" if tik else r"[a-z0-9_.]{1,30}"
            raw = data[network].lower()
            if raw.startswith("https://"):
                raw = re.split("[?#]", raw)[0]
            match = re.fullmatch(rf"(?:@?|https://(?:www\.)?{host})({handle})/?", raw)
            if not match or match[1].endswith(".") or ".." in match[1]:
                self.add_error(network, "Use a username or a profile URL for the selected platform.")
            else:
                data[network] = match[1]
        return data


def picker_context(platform=None):
    rows = ReferenceProfile.objects.prefetch_related("profiles")
    if platform == "instagram":
        rows = rows.exclude(instagram="")
    options = []
    for creator in rows:
        tags = " ".join(str(p.pk) for p in creator.profiles.all()) or "unassigned"
        for network in ("instagram", "tiktok"):
            handle = getattr(creator, network)
            if handle and (not platform or platform == network):
                options.append(dict(platform=network, username=handle, tags=tags))
    options.sort(key=lambda option: option["username"])
    return {"bookmarks": options, "bookmark_models": Profile.objects.all()}


def object_id(key):
    if not re.fullmatch("[1-9][0-9]{0,17}", key):
        raise Http404
    return int(key)


def save_creator(form, entry):
    data = form.cleaned_data
    try:
        with transaction.atomic():
            creator = (get_object_or_404(ReferenceProfile.objects.select_for_update(), pk=entry)
                       if entry else ReferenceProfile())
            for field in ("name", "instagram", "tiktok"):
                setattr(creator, field, data[field])
            creator.save()
            creator.profiles.set(data["profiles"])
    except IntegrityError as exc:
        # Let PostgreSQL enforce exclusivity even when two tabs submit concurrently.
        for network in ("instagram", "tiktok"):
            if exc.__cause__.diag.constraint_name == f"creator_unique_{network}":
                form.add_error(network, f"@{data[network]} already belongs to another creator. "
                                        "Edit that profile or remove the account there first.")
                return False
        raise
    return True


@never_cache
@require_http_methods(["GET", "HEAD", "POST"])
def saved_accounts(request, pk=None):
    library = reverse("reference_library")
    if pk:
        if request.method == "POST":
            return HttpResponseBadRequest("Reopen Reference profiles to make changes.")
        return redirect(f"{library}?model={get_object_or_404(Profile, pk=object_id(pk)).pk}")

    key = request.GET.get("model", "")
    profile = get_object_or_404(Profile, pk=object_id(key)) if key and key != "unassigned" else None
    entry = None
    form = AccountForm(initial={"profiles": [profile.pk] if profile else []})
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "delete":
            if request.POST.get("confirm") != "global":
                return HttpResponseBadRequest("Confirm removal from all models.")
            with transaction.atomic():
                creator = get_object_or_404(ReferenceProfile.objects.select_for_update(),
                                            pk=object_id(request.POST.get("entry", "")))
                creator.delete()
            return redirect(library)
        if action != "save":
            return HttpResponseBadRequest("Reopen Reference profiles to make changes.")
        if request.POST.get("entry"):
            entry = object_id(request.POST["entry"])
        form = AccountForm(request.POST)
        if form.is_valid() and save_creator(form, entry):
            return redirect(library + "?result=saved")
    return render(request, "saved_accounts.html", {
        "profile": profile, "accounts": ReferenceProfile.objects.prefetch_related("profiles"),
        "form": form, "entry": entry, "models": Profile.objects.all(),
        "filter_key": key, "result": request.GET.get("result") if request.method == "GET" else None,
    })
