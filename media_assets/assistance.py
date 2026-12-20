"""Offline D3 trial. Only technical source observations are cached."""
from io import BytesIO
from pathlib import Path
import subprocess
import tempfile

from django.core.cache import cache
from PIL import Image, ImageOps

from .uploads import fetch_image


def first_frame(data):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "clip.mp4"
        path.write_bytes(data)
        result = subprocess.run([
            "ffmpeg", "-nostdin", "-v", "error", "-max_alloc", "67108864",
            "-protocol_whitelist", "file", "-f", "mov", "-enable_drefs", "0",
            "-max_streams", "2", "-threads", "2", "-i", str(path), "-map", "0:v:0",
            "-frames:v", "1", "-vf", "scale=96:96", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"
        ], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=True, timeout=8, env={})
        return Image.frombytes("RGB", (96, 96), result.stdout)


def observations(owner, record):
    key = f"analysis:local:palette96-first:v1:{owner.pk}:{record.sha256}"
    cached = cache.get(key)
    if cached:
        return cached, True
    _, data = fetch_image(owner, record.pk, source=True)
    if record.duration_ms:
        frame = first_frame(data)
        w, h = record.width, record.height
        description = f"{record.duration_ms / 1000:g}s clip · first frame"
    else:
        with Image.open(BytesIO(data)) as image:
            frame = ImageOps.exif_transpose(image)
            w, h = frame.size
            frame.thumbnail((96, 96))
        description = "Still image"
    quantized = frame.convert("RGB").quantize(colors=3)
    colors = quantized.convert("RGB").getcolors()
    palette = ", ".join("#%02X%02X%02X" % rgb for _, rgb in sorted(colors, reverse=True))
    orientation = "portrait" if h > w else "landscape" if w > h else "square"
    facts = dict(description=f"{description} · {w} × {h} · {orientation}", palette=palette)
    cache.set(key, facts, 3600)
    return facts, False


def suggest(facts, settings, views, video, clip):
    ratio = settings["aspect_ratio"]
    framing = "natural framing" if ratio in ("adaptive", "auto") else f"a {ratio} frame"
    goal = f"a {settings['duration']}-second video" if video else "a still image"
    lines = [f"Create {goal} with {framing}. Use {facts['palette']} as the starting palette."]
    if views:
        lines.append(f"Keep the subject consistent with the master views ({', '.join(views)}).")
    if settings["source_role"] == "reference":
        lines.append(f"Use the supplied {'clip' if clip else 'image'} for composition and lighting.")
    if video:
        lines.append("Keep motion continuous and framing stable." +
                     (" Use natural ambient sound." if settings["audio"] == "On" else " Keep the clip silent."))
    if settings["instructions"]:
        lines.append(settings["instructions"])
    return "\n".join(lines)
