from django import forms
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from .models import UploadProfile, Profile


class DraftForm(forms.Form):
    creator = forms.RegexField(r"^[A-Za-z0-9_@-]+$", max_length=128, label="Upload-Post profile username")
    instagram = forms.RegexField(r"^[A-Za-z0-9_.=-]+$", required=False, max_length=128, label="Instagram account ID")
    tiktok = forms.RegexField(r"^[A-Za-z0-9_.=-]+$", required=False, max_length=128, label="TikTok account ID")
    facebook = forms.RegexField(r"^[0-9]+$", required=False, max_length=128, label="Facebook Page ID")

    def clean(self):
        values = super().clean()
        if not any(values.get(key) for key in ("instagram", "tiktok", "facebook")):
            raise forms.ValidationError("Enter at least one destination ID.")
        return values


@never_cache
@require_http_methods(["GET", "HEAD", "POST"])
@transaction.atomic
def preferences(request, pk):
    writing = request.method == "POST"
    profiles = Profile.objects.select_for_update() if writing else Profile.objects
    profile = get_object_or_404(profiles, pk=pk)
    draft = UploadProfile.objects.filter(profile=profile).first()
    action = request.POST.get("action") if writing else None
    mapping = DraftForm(request.POST if action == "mapping" else None, initial={
        key: getattr(draft, key) for key in DraftForm.base_fields
    } if draft else {})
    forms_by_action = {"mapping": mapping, "unlink": mapping}
    if writing and (not profile.active or action not in forms_by_action):
        from django.http import HttpResponseForbidden
        return HttpResponseForbidden()
    if writing and (action == "unlink" or forms_by_action[action].is_valid()):
        try:
            with transaction.atomic():
                if action == "mapping":
                    UploadProfile.objects.update_or_create(profile=profile, defaults=mapping.cleaned_data)
                    event = "Upload-Post mapping saved"
                else:
                    if draft:
                        draft.delete()
                    event = "Upload-Post mapping cleared"
                profile.settings_events.create(actor=request.user, action=event)
        except IntegrityError as exc:
            constraint = exc.__cause__.diag.constraint_name
            if constraint and constraint.startswith("unique_upload_"):
                mapping.add_error(None, "This profile or account ID is reserved by another model.")
            else:
                raise
        else:
            return redirect(reverse("preferences", args=[profile.pk]) + "?saved=" + action)
    return render(request, "preferences.html", {
        "profile": profile, "mapping": mapping,
        "draft": draft,
        "events": profile.settings_events.order_by("-pk")[:5],
        "saved": not writing and request.GET.get("saved") in forms_by_action,
    }, status=400 if writing else 200)
