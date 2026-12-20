"""Kie createTask dry runs. Reserved .invalid addresses cannot deliver media."""
from decimal import Decimal
from uuid import uuid5

from .output_options import IMAGE_RATES, VIDEO_RATES


def media_slot(record, video):
    if not video:
        return record.content_type in ("image/jpeg", "image/png") and record.size_bytes <= 30_000_000
    w, h = record.width, record.height
    clip = bool(record.duration_ms)
    return (w and h and min(w, h) >= 240 and max(w, h) <= (4096 if clip else 8000)
            and max(w, h) <= 8 * min(w, h)
            and record.size_bytes <= (100_000_000 if clip else 20_000_000)
            and (record.content_type == "video/mp4" if clip else record.content_type in ("image/jpeg", "image/png")))


def dry_requests(job):
    if not job.dry_run:
        raise ValueError("Only offline checks are supported.")
    return candidate_plan(job)


def candidate_plan(job):
    data = job.snapshot
    inputs = data["inputs"]
    video = data["engine"] == "Wan 3.0"
    model = {"Wan 3.0": "wan/3-0-video", "Nano Banana Pro": "nano-banana-pro"}[data["engine"]]
    count = inputs["candidates"]
    if count not in range(1, 5) or not inputs["prompt"].strip():
        raise ValueError("Invalid candidate count or prompt.")
    images = [f"https://offline.invalid/master/{ref['id']}" for ref in data["references"]]
    clips = []
    seconds = 0
    if inputs["source_role"] == "reference":
        record = job.source.original
        if not media_slot(record, video):
            raise ValueError("Unsupported source reference.")
        if record.duration_ms:
            if not 1000 <= record.duration_ms <= 15000:
                raise ValueError("Invalid clip duration.")
            seconds = (record.duration_ms + 999) // 1000
            clips.append("https://offline.invalid/source.mp4")
        else:
            images.append("https://offline.invalid/source-image")
    if len(images) > (10 if video else 8):
        raise ValueError("Too many reference images.")
    body = {name: inputs[name] for name in ("prompt", "aspect_ratio", "resolution")}
    if video:
        if not 2 <= inputs["duration"] <= 30 - seconds:
            raise ValueError("Invalid output duration.")
        body.update(duration=inputs["duration"], audio=inputs["audio"] == "On")
        if images:
            body["reference_image_urls"] = images
        if clips:
            body["reference_video_urls"] = clips
        credits = VIDEO_RATES[inputs["resolution"]] * (inputs["duration"] + seconds)
    else:
        body.update(output_format=inputs["output_format"].lower(), image_input=images)
        credits = IMAGE_RATES[inputs["resolution"]]
    if Decimal(data["estimate_usd"]) != credits * count * Decimal("0.005"):
        raise ValueError("Estimate changed.")
    return [(uuid5(job.pk, str(i)), {"model": model, "input": body.copy()}) for i in range(count)]
