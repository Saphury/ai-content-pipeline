"""Local account bookmarks. No connection to publishing or external APIs."""
import re

from django import forms
from django.db import transaction
from django.http import Http404, HttpResponseBadRequest
from django.urls import reverse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from .models import Profile, ReferenceProfile


class ModelChoices(forms.ModelMultipleChoiceField):
    def label_from_instance(self, obj):
        return f"{obj.code} · {obj.name}"


class Assignments(forms.Form):
    profiles = ModelChoices(
        queryset=Profile.objects.all(), required=False, widget=forms.CheckboxSelectMultiple,
        label="Models (optional)",
    )


class AccountForm(Assignments):
    field_order = ["platform", "account", "profiles"]
    platform = forms.ChoiceField(choices=ReferenceProfile._meta.get_field("platform").choices)
    account = forms.CharField(label="Username or profile URL", max_length=500)

    def clean_account(self):
        tik = self.cleaned_data.get("platform") == "tiktok"
        host = r"tiktok\.com/@" if tik else r"instagram\.com/"
        handle = r"[a-z0-9_][a-z0-9_.]{0,23}" if tik else r"[a-z0-9_.]{1,30}"
        raw = self.cleaned_data["account"].lower()
        if raw.startswith("https://"):
            raw = re.split("[?#]", raw)[0]
        match = re.fullmatch(rf"(?:@?|https://(?:www\.)?{host})({handle})/?", raw)
        if not match or match[1].endswith(".") or ".." in match[1]:
            raise forms.ValidationError("Use a username or a profile URL for the selected platform.")
        return match[1]


def picker_context(platform=None):
    accounts = ReferenceProfile.objects.prefetch_related("profiles")
    if platform:
        accounts = accounts.filter(platform=platform)
    return {"bookmarks": accounts, "bookmark_models": Profile.objects.all()}


def library_url(key):
    return reverse("reference_library") + (f"?model={key}" if key else "")


def model_for(key):
    if not re.fullmatch("[1-9][0-9]{0,17}", key):
        raise Http404
    return get_object_or_404(Profile, pk=key)


@never_cache
@require_http_methods(["GET", "HEAD", "POST"])
def saved_accounts(request, pk=None):
    if pk:
        # Never reinterpret a legacy per-model removal as a global delete.
        if request.method == "POST":
            return HttpResponseBadRequest("Reopen Reference profiles to make changes.")
        return redirect(library_url(model_for(pk).pk))

    key = request.GET.get("model", "")
    profile = model_for(key) if key and key != "unassigned" else None
    accounts = ReferenceProfile.objects.prefetch_related("profiles")
    if profile:
        accounts = accounts.filter(profiles=profile)
    elif key:
        accounts = accounts.filter(profiles__isnull=True)

    form = AccountForm(initial={"profiles": [profile.pk] if profile else []})
    if request.method == "POST":
        action = request.POST.get("action", "save")
        if action == "save":
            form = AccountForm(request.POST)
            if form.is_valid():
                data = form.cleaned_data
                tags = data["profiles"]
                with transaction.atomic():
                    account, created = ReferenceProfile.objects.select_for_update().get_or_create(
                        platform=data["platform"], username=data["account"])
                    account.profiles.add(*tags)
                    visible = accounts.filter(pk=account.pk).exists()
                url = library_url(key if visible else "")
                result = "saved" if created else "existing"
                return redirect(f"{url}{'&' if '?' in url else '?'}result={result}#account-{account.pk}")
        elif action in ("assign", "delete"):
            entry = request.POST.get("entry", "")
            if not re.fullmatch("[1-9][0-9]{0,17}", entry):
                raise Http404
            with transaction.atomic():
                account = get_object_or_404(accounts.select_for_update(of=("self",)), pk=entry)
                if action == "delete":
                    if request.POST.get("confirm") != "global":
                        return HttpResponseBadRequest("Confirm removal from all models.")
                    account.delete()
                else:
                    assignments = Assignments(request.POST)
                    if not assignments.is_valid():
                        return HttpResponseBadRequest("Check the model selection and try again.")
                    account.profiles.set(assignments.cleaned_data["profiles"])
            return redirect(library_url(key))
        else:
            return HttpResponseBadRequest("Unknown action.")
    return render(request, "saved_accounts.html", {
        "profile": profile, "accounts": accounts, "form": form,
        "models": Profile.objects.all(), "filter_key": key, "result": request.GET.get("result"),
    })
