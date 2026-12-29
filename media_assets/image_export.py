"""Processed JPEG export copies with the fixed iPhone 17 Pro Max profile.

Every export is a new JPEG with all source metadata stripped, the iPhone
profile written and a light SynthID scrub applied. Originals are never written.
"""
from io import BytesIO
from math import ceil

from PIL import Image, ImageFilter, ImageOps

from .export_preset import iphone_exif
from .storage import MAX_VIDEO_BYTES


class ExportBlocked(ValueError):
    pass


UNSUPPORTED = "This media could not be processed automatically. No derivative released."
INVALID = "Media integrity or compatibility check failed. No derivative released."

MAX_PIXELS = 25_000_000


def frame_size(width, height, ratio, mode, *, video=False):
    if ratio == "original":
        return width, height
    if ratio not in ("9:16", "4:5", "1:1", "16:9") or mode not in ("crop", "fit"):
        raise ExportBlocked(INVALID)
    x, y = map(int, ratio.split(":"))
    step = 2 if video else 1
    x, y = x * step, y * step
    if mode == "crop":
        units = min(width // x, height // y)
    else:
        units = ceil(max(width / x, height / y))
    if video:
        units = min(units, 1920 // max(x, y), 1080 // min(x, y))
    else:
        units = min(units, 8192 // max(x, y), int((25000000 / (x * y)) ** .5))
    if units < 1:
        raise ExportBlocked("This media is too small for the selected aspect ratio.")
    return x * units, y * units


def flatten(image):
    """Return an opaque RGB image, placing transparency on black."""
    if image.mode in ("RGBA", "LA", "PA") or (image.mode == "P" and "transparency" in image.info):
        rgba = image.convert("RGBA")
        background = Image.new("RGBA", rgba.size, (0, 0, 0, 255))
        return Image.alpha_composite(background, rgba).convert("RGB")
    return image.convert("RGB")


def scrub(image, dimensions):
    """Inset crop back to the same dimensions, then a mild sharpen."""
    width, height = dimensions
    trim_x = max(1, round(width * 0.01))
    trim_y = max(1, round(height * 0.01))
    if width - 2 * trim_x >= 1 and height - 2 * trim_y >= 1:
        image = image.crop((trim_x, trim_y, width - trim_x, height - trim_y))
    image = image.resize(dimensions, Image.Resampling.LANCZOS)
    return image.filter(ImageFilter.UnsharpMask(radius=1, percent=40, threshold=2))


def process_image(data, ratio, mode, when=None):
    try:
        with Image.open(BytesIO(data), formats=["PNG", "JPEG"]) as image:
            if image.width * image.height > MAX_PIXELS or getattr(image, "is_animated", False):
                raise ExportBlocked(INVALID)
            image.load()
            icc = image.info.get("icc_profile")
            source = ImageOps.exif_transpose(image)
            dimensions = source.size if ratio == "original" else frame_size(*source.size, ratio, mode)
            rendered = flatten(source)
            if ratio != "original":
                if mode == "crop":
                    rendered = ImageOps.fit(rendered, dimensions, method=Image.Resampling.LANCZOS)
                else:
                    rendered.thumbnail(dimensions, Image.Resampling.LANCZOS)
                    canvas = Image.new("RGB", dimensions, "black")
                    canvas.paste(rendered, ((dimensions[0] - rendered.width) // 2,
                                            (dimensions[1] - rendered.height) // 2))
                    rendered = canvas
            rendered = scrub(rendered, dimensions)
            rendered.info.clear()
            exif = iphone_exif(dimensions[0], dimensions[1], when)
            stream = BytesIO()
            rendered.save(stream, format="JPEG", quality=95, subsampling=0,
                          dpi=(72, 72), icc_profile=icc, exif=exif.tobytes())
            output = stream.getvalue()
    except ExportBlocked:
        raise
    except (OSError, ValueError, SyntaxError, OverflowError, EOFError) as exc:
        raise ExportBlocked(INVALID) from exc
    if len(output) > MAX_VIDEO_BYTES:
        raise ExportBlocked("The processed copy exceeds the 25 MiB development limit.")
    with Image.open(BytesIO(output), formats=["JPEG"]) as check:
        check.load()
        saved = check.getexif()
        if (check.format != "JPEG" or check.size != dimensions
                or check.info.get("icc_profile") != icc or saved.get(274, 1) != 1
                or saved.get(271) != "Apple" or saved.get(272) != "iPhone 17 Pro Max"):
            raise ExportBlocked(INVALID)
    label = "JPEG" if ratio == "original" else "Reframed JPEG"
    report = (f"{label} · iPhone 17 Pro Max profile · provenance stripped · "
              "SynthID scrub applied (unverified) · original retained.")
    return output, dict(mime="image/jpeg", width=dimensions[0], height=dimensions[1], report=report)
