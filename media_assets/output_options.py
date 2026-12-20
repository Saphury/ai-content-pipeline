"""Local Kie.ai planning estimates only. See docs/milestone-d.md for rate sources."""
from decimal import Decimal

from django import forms

IMAGE_RATES = {"1K": 18, "2K": 18, "4K": 24}
VIDEO_RATES = {"480P": 8, "720P": 16, "1080P": 32}
IMAGE_RATIOS = ("1:1", "2:3", "3:2", "3:4", "4:3", "4:5", "5:4", "9:16", "16:9", "21:9", "auto")
VIDEO_RATIOS = ("adaptive", "16:9", "4:3", "1:1", "3:4", "9:16")


def options(values, initial):
    return forms.ChoiceField(choices=[(value, value) for value in values], initial=initial)


class Composition(forms.Form):
    references = forms.MultipleChoiceField(required=False)
    prompt = forms.CharField(max_length=10000, label="Editable prompt", widget=forms.Textarea(attrs={"rows": 5}))
    instructions = forms.CharField(required=False, max_length=3000, label="Creative instructions (optional)",
                                   widget=forms.Textarea(attrs={"rows": 3}))
    candidates = forms.TypedChoiceField(choices=[(n, n) for n in range(1, 5)], initial=1, coerce=int)
    source_role = forms.ChoiceField(label="Source use", choices=[
        ("guide", "Prompt guidance only"), ("reference", "Include as a reference")])

    def __init__(self, data, *, video, source, refs):
        self.video = video
        self.source = source.original
        self.refs = {key: ref.original for key, _, ref in refs}
        super().__init__(data, initial={"references": list(self.refs)})
        self.fields["references"].choices = [(key, label) for key, label, _ in refs]
        if video:
            self.fields.update(resolution=options(VIDEO_RATES, "720P"), aspect_ratio=options(VIDEO_RATIOS, "9:16"),
                               duration=forms.IntegerField(min_value=2, max_value=30, initial=5,
                                                           label="Output seconds"),
                               audio=options(("On", "Off"), "On"))
        else:
            self.fields.update(resolution=options(IMAGE_RATES, "1K"), aspect_ratio=options(IMAGE_RATIOS, "9:16"),
                               output_format=options(("PNG", "JPG"), "PNG"))

    def clean(self):
        data = super().clean()
        if self.errors:
            return data
        ids = data["references"]
        if len(ids) != len(set(ids)):
            raise forms.ValidationError("Choose each master only once.")
        images = [self.refs[key] for key in ids]
        self.reference_seconds = 0
        if data["source_role"] == "reference":
            if self.source.duration_ms is None:
                images.append(self.source)
            else:
                ms = self.source.duration_ms
                if not self.video or not 1000 <= ms <= 15000:
                    raise forms.ValidationError("Wan accepts a 1–15 second clip. Choose prompt guidance for longer or shorter clips.")
                self.reference_seconds = (ms + 999) // 1000
                if self.reference_seconds + data["duration"] > 30:
                    raise forms.ValidationError("Reference and output together must fit within 30 seconds.")
        limit = 10 if self.video else 8
        if len(images) > limit:
            raise forms.ValidationError(f"Choose up to {limit} images, including any source image used as a reference.")
        return data

    def estimate(self):
        data = self.cleaned_data
        resolution = data["resolution"]
        if self.video:
            rate = VIDEO_RATES[resolution]
            unit = rate * (data["duration"] + self.reference_seconds)
        else:
            rate = unit = IMAGE_RATES[resolution]
        credits = unit * data["candidates"]
        return dict(rate=rate, unit=unit, credits=credits, usd=credits * Decimal("0.005"),
                    reference_seconds=self.reference_seconds)
