"""Local account bookmarks. No connection to publishing or external APIs."""
import re

from django import forms
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from .models import Profile, ReferenceProfile


class AccountForm(forms.Form):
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


@never_cache
@require_http_methods(["GET", "HEAD", "POST"])
def saved_accounts(request, pk):
    profile = get_object_or_404(Profile, pk=pk)
    accounts = profile.reference_profiles
    if request.method == "POST" and "remove" in request.POST:
        key = request.POST["remove"]
        if not re.fullmatch("[1-9][0-9]{0,17}", key):
            raise Http404
        get_object_or_404(accounts, pk=key).delete()
        return redirect("saved_accounts", pk=pk)
    form = AccountForm(request.POST if request.method == "POST" else None)
    if form.is_valid():
        _, created = accounts.get_or_create(platform=form.cleaned_data["platform"],
                                            username=form.cleaned_data["account"])
        if created:
            return redirect("saved_accounts", pk=pk)
        form.add_error("account", "Already saved for this model.")
    return render(request, "saved_accounts.html", {"profile": profile, "accounts": accounts.all(), "form": form})
