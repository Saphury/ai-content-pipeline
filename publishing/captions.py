from django import forms
from django.conf import settings
from django.db import IntegrityError, transaction
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from profiles.models import Profile
from .models import Caption


class CaptionForm(forms.ModelForm):
    class Meta:
        model = Caption
        fields = ["profile", "title", "body"]
        labels = {"profile": "Available to", "body": "Caption"}
        widgets = {"body": forms.Textarea(attrs={"rows": 4})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["profile"].queryset = Profile.objects.filter(active=True)
        self.fields["profile"].empty_label = "All models"
        self.fields["profile"].label_from_instance = lambda profile: f"{profile.code} · {profile.name}"
        self.fields["profile"].disabled = bool(self.instance.pk)


@never_cache
@require_http_methods(["GET", "POST"])
@transaction.atomic
def captions(request, pk=None):
    if settings.PRODUCTION or not request.user.is_owner:
        raise Http404
    rows = Caption.objects.filter(owner=request.user, archived=False)
    writing = request.method == "POST"
    current = None
    if pk is not None:
        if pk > 2**63-1:
            raise Http404
        current = get_object_or_404(rows.select_for_update() if writing else rows, pk=pk)
        if writing and request.POST.get("version") != str(current.version):
            return HttpResponse("Caption changed. Refresh before editing.", status=409)
        if writing and request.POST.get("action") == "archive":
            current.archived = True
            current.save(update_fields=["archived"])
            return redirect("captions")
    form = CaptionForm(request.POST if writing else None, instance=current)
    if writing and form.is_valid():
        caption = form.save(commit=False)
        caption.owner = request.user
        if current:
            caption.version += 1
        try:
            with transaction.atomic():
                caption.save()
        except IntegrityError:
            if current:
                caption.version -= 1
            form.add_error("title", "Choose a different title for this model or shared list.")
        else:
            return redirect("captions")
    return render(request, "captions.html", dict(form=form, current=current,
        captions=rows.select_related("profile")))
