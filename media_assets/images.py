from io import BytesIO
from pathlib import Path
import re
import struct
import warnings

from PIL import Image, ImageOps

from .storage import MAX_BYTES, MAX_REFERENCE_BYTES

FORMATS = {"JPEG": ("image/jpeg", {".jpg", ".jpeg"}), "PNG": ("image/png", {".png"})}


class InvalidImage(Exception):
    pass


def inspect_upload(upload, *, source=False, reference=False):
    megapixels = 24 if source else 12
    limit = MAX_REFERENCE_BYTES if reference else MAX_BYTES
    if not upload or not 0 < upload.size <= limit:
        raise InvalidImage(f"Choose one non-empty image up to {limit // (1024 * 1024)} MiB.")
    data = upload.read(limit + 1)
    if len(data) != upload.size:
        raise InvalidImage("The upload was incomplete. Choose the file again.")
    name = Path(upload.name)
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(BytesIO(data), formats=list(FORMATS)) as image:
                if image.format not in FORMATS:
                    raise InvalidImage("Choose a still PNG or JPEG image.")
                mime, extensions = FORMATS[image.format]
                if name.suffix.lower() not in extensions or upload.content_type != mime:
                    raise InvalidImage("The file type must match its PNG or JPEG extension.")
                width, height = image.size
                if max(image.size) > 6000 or width * height > megapixels * 1_000_000:
                    raise InvalidImage(f"Use up to {megapixels} megapixels and 6,000 pixels per side.")
                if getattr(image, "is_animated", False):
                    raise InvalidImage("Choose a still image. Animated files are unsupported.")
                image.verify()
            with Image.open(BytesIO(data), formats=list(FORMATS)) as decoded:
                decoded.load()
    except (Image.DecompressionBombError, Image.DecompressionBombWarning, OSError,
            ValueError, SyntaxError, struct.error, OverflowError, EOFError) as exc:
        raise InvalidImage("Choose a valid, undamaged PNG or JPEG image.") from exc
    stem = re.sub(r"[^a-zA-Z0-9 _-]", "_", name.stem)[:80].strip() or "image"
    return data, stem + name.suffix.lower(), mime, width, height


def thumbnail(data):
    # Render only a small, metadata-free preview inline. Downloads retain original bytes.
    with Image.open(BytesIO(data), formats=list(FORMATS)) as image:
        image.thumbnail((400, 300))
        preview = ImageOps.exif_transpose(image).convert("RGBA")
        preview.info.clear()
        output = BytesIO()
        preview.save(output, format="PNG")
        return output.getvalue()
