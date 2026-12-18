from django import forms
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from .models import Profile, ProfileChange


class ProfileForm(forms.Form):
    name = forms.CharField(label="Display name", max_length=100)
    status = forms.ChoiceField(choices=[("active", "Active"), ("inactive", "Inactive")],
                               initial="active")


@never_cache
@require_http_methods(["GET", "POST", "HEAD"])
def workspace(request, pk=None):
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
        "profiles": Profile.objects.all(), "selected": profile, "form": form,
        "changes": profile.changes.order_by("-id")[:5] if profile else [],
    })
