from django import forms
from django.db import DatabaseError, IntegrityError, transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from media_assets.images import InvalidImage
from media_assets.storage import StorageError
from media_assets.uploads import upload_image
from .models import Pose, Profile, ProfileChange, ReferenceVersion, reference_choices


class ProfileForm(forms.Form):
    name = forms.CharField(label="Display name", max_length=100)
    status = forms.ChoiceField(choices=[("active", "Active"), ("inactive", "Inactive")],
                               initial="active")


@never_cache
@require_http_methods(["GET", "POST", "HEAD"])
def workspace(request, pk=None):
    from config.workspace import portraits
    if pk is not None:
        pk = int(pk)
    profile = get_object_or_404(Profile, pk=pk) if pk is not None else None
    initial = {"name": profile.name, "status": "active" if profile.active else "inactive"} if profile else {}
    form = ProfileForm(request.POST if request.method == "POST" else None, initial=initial)
    if form.is_valid():
        name = form.cleaned_data["name"]
        active = form.cleaned_data["status"] == "active"
        try:
            with transaction.atomic():
                current = Profile.objects.select_for_update().get(pk=pk) if profile else Profile()
                if not current.pk or (current.name, current.active) != (name, active):
                    current.name, current.active = name, active
                    current.save()
                    ProfileChange.objects.create(profile=current, actor=request.user,
                                                 name=name, active=active)
        except IntegrityError as exc:
            if exc.__cause__.diag.constraint_name != "profile_unique_name":
                raise
            form.add_error("name", "That name already belongs to a profile.")
        else:
            return redirect("profile", pk=current.pk)
    return render(request, "profiles.html", {
        "profiles": portraits(request.user), "selected": profile, "form": form,
        "changes": profile.changes.order_by("-id")[:5] if profile else [],
    })


@never_cache
@require_http_methods(["GET", "POST", "HEAD"])
def references(request, profile_id):
    profile = get_object_or_404(Profile, pk=profile_id)
    error, status = "", 200
    if request.method == "POST":
        pose = request.POST.get("pose")

        adding = pose == "new"
        label = " ".join(request.POST.get("label", "").split())
        if adding:
            pose = "extra:" + label

        def reserve(record):
            current = Profile.objects.select_for_update().get(pk=profile.pk)
            if adding:
                labels = [p.label for p in Pose] + [
                    title for _, title in reference_choices(current, request.user)]
                if label.casefold() in {title.casefold() for title in labels}:
                    raise InvalidImage("Choose a different name for this model’s reference.")
            latest = current.references.filter(pose=pose).first()
            previous = latest.version if latest else 0
            if not current.active or request.POST.get("previous") != str(previous):
                raise InvalidImage("The profile or reference changed. Refresh before uploading.")
            ReferenceVersion.objects.create(profile=current, pose=pose, version=previous + 1,
                                            original=record)

        try:
            if adding and (not label or len(label) > 48 or not label.isprintable()):
                raise InvalidImage("Enter a reference name of 1 to 48 characters.")
            if not profile.active or (not adding and pose not in Pose.values and
                                      pose not in dict(reference_choices(profile, request.user))):
                raise InvalidImage("Choose an active profile and a valid reference category.")
            if list(request.FILES) != ["image"] or len(request.FILES.getlist("image")) != 1:
                raise InvalidImage("Choose exactly one image.")
            record = upload_image(request.user, request.FILES["image"], attach_record=reserve)
        except InvalidImage as exc:
            error, status = str(exc), 400
        except (StorageError, DatabaseError):
            error, status = "Save unconfirmed. Check the current version before retrying.", 503
        else:
            return redirect(request.path + "#ref-" + record.pk.hex)

    groups = {pose.value: [] for pose in Pose}
    for ref in profile.references.select_related("original").filter(
        original__owner=request.user, original__state="ready"
    ):
        groups.setdefault(ref.pose, []).append(ref)
    slots = [(key, dict(Pose.choices).get(key, key.removeprefix("extra:")), versions[0] if versions else None, versions[1:])
             for key, versions in groups.items()]
    return render(request, "references.html", {
        "profile": profile, "slots": slots, "error": error,
        "count": sum(bool(groups[p]) for p in Pose), "extras": len(groups) - len(Pose),
    }, status=status)
