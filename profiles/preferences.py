from django import forms
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from .models import InstagramDraft, Pose, Profile, SavedText


class TextForm(forms.ModelForm):
    class Meta:
        model = SavedText
        fields = ["title", "body", "preferred"]
        labels = {"body": "Text", "preferred": "Use as default for this model"}
        widgets = {"body": forms.Textarea(attrs={"rows": 5})}


class PoseForm(forms.Form):
    poses = forms.MultipleChoiceField(required=False, widget=forms.CheckboxSelectMultiple,
                                      label="Preferred references")

    def __init__(self, data, profile, owner):
        super().__init__(data, initial={"poses": profile.preferred_poses})
        available = set(profile.references.filter(
            original__owner=owner, original__state="ready"
        ).values_list("pose", flat=True))
        self.fields["poses"].choices = [(p.value, p.label) for p in Pose if p in available]


class DraftForm(forms.Form):
    zernio_profile = forms.RegexField(r"^[A-Za-z0-9_-]+$", max_length=128, label="Zernio profile ID")
    account = forms.RegexField(r"^[A-Za-z0-9_-]+$", max_length=128, label="Zernio Instagram account ID")


@never_cache
@require_http_methods(["GET", "HEAD", "POST"])
@transaction.atomic
def preferences(request, pk, kind="prompt", item=None):
    writing = request.method == "POST"
    profiles = Profile.objects.select_for_update() if writing else Profile.objects
    profile = get_object_or_404(profiles, pk=pk)
    existing = get_object_or_404(profile.texts, pk=item, kind=kind) if item else None
    draft = InstagramDraft.objects.filter(profile=profile).first()
    action = request.POST.get("action") if writing else None
    text = TextForm(request.POST if action == "text" else None, instance=existing)
    poses = PoseForm(request.POST if action == "poses" else None, profile, request.user)
    mapping = DraftForm(request.POST if action == "mapping" else None, initial={
        "zernio_profile": draft.zernio_profile, "account": draft.account,
    } if draft else {})
    forms_by_action = {"text": text, "poses": poses, "mapping": mapping, "unlink": mapping}
    if writing and (not profile.active or action not in forms_by_action):
        from django.http import HttpResponseForbidden
        return HttpResponseForbidden()
    if writing and (action == "unlink" or forms_by_action[action].is_valid()):
        try:
            with transaction.atomic():
                if action == "text":
                    entry = text.save(commit=False)
                    entry.profile, entry.kind = profile, kind
                    if entry.preferred:
                        profile.texts.filter(kind=kind, preferred=True).exclude(pk=entry.pk).update(preferred=False)
                    entry.save()
                    event = f"{entry.get_kind_display()} saved · #{entry.pk}"
                elif action == "poses":
                    profile.preferred_poses = list(dict.fromkeys(poses.cleaned_data["poses"]))
                    profile.save(update_fields=["preferred_poses", "updated_at"])
                    event = "Reference defaults saved"
                elif action == "mapping":
                    InstagramDraft.objects.update_or_create(profile=profile, defaults=mapping.cleaned_data)
                    event = "Instagram draft saved"
                else:
                    if draft:
                        draft.delete()
                    event = "Instagram draft cleared"
                profile.settings_events.create(actor=request.user, action=event)
        except IntegrityError as exc:
            constraint = exc.__cause__.diag.constraint_name
            if constraint == "unique_model_text":
                text.add_error("title", "Choose a different title for this model.")
            elif constraint in ("unique_zernio_profile", "unique_instagram_account"):
                mapping.add_error(None, "This profile or account ID is reserved by another model.")
            else:
                raise
        else:
            return redirect(reverse("preferences", args=[profile.pk, kind]) + "?saved=" + action)
    return render(request, "preferences.html", {
        "profile": profile, "text": text, "poses": poses, "mapping": mapping,
        "kind": kind, "editing": existing, "draft": draft,
        "entries": profile.texts.filter(kind=kind),
        "events": profile.settings_events.order_by("-pk")[:5],
        "saved": not writing and request.GET.get("saved") in forms_by_action,
    }, status=400 if writing else 200)
