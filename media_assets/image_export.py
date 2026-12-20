"""Conservative private image derivatives. Never write to an original."""
from io import BytesIO
from math import ceil
from struct import pack
from zlib import crc32

from PIL import Image, ImageOps

from .storage import MAX_VIDEO_BYTES


class ExportBlocked(ValueError):
    pass


UNSUPPORTED = "Unrecognized, rights-bearing or provenance metadata needs review. No derivative released."
INVALID = "Media integrity or compatibility check failed. No derivative released."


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


def technical_exif(image):
    exif = image.getexif()
    if exif.get(274, 1) not in range(1, 9):
        raise ExportBlocked(INVALID)
    if any(tag in exif for tag in (33432, 33723, 34377, 700)):
        raise ExportBlocked(UNSUPPORTED)
    technical = Image.Exif()
    if exif.get(274, 1) != 1:
        technical[274] = exif[274]
    if 34665 in exif:
        color = exif.get_ifd(34665).get(40961)
        if color is not None:
            technical[34665] = {40961: color}
    return technical


def png_copy(data, exif):
    output = bytearray(data[:8])
    pos = 8
    while pos + 12 <= len(data):
        size = int.from_bytes(data[pos:pos+4], "big")
        kind = data[pos+4:pos+8]
        end = pos + size + 12
        if end > len(data) or crc32(data[pos+4:end-4]) != int.from_bytes(data[end-4:end], "big"):
            raise ExportBlocked(INVALID)
        if kind in (b"IHDR", b"IDAT", b"IEND", b"PLTE", b"tRNS", b"gAMA", b"iCCP",
                    b"cHRM", b"sRGB", b"sBIT", b"pHYs", b"bKGD", b"cICP"):
            output.extend(data[pos:end])
        elif kind == b"eXIf":
            if exif:
                body = b"eXIf" + exif.tobytes()[6:]
                output.extend(pack(">I", len(body)-4) + body + pack(">I", crc32(body)))
        elif kind in (b"tEXt", b"zTXt", b"iTXt"):
            key = data[pos+8:end-4].split(b"\x00", 1)[0].lower()
            if key not in {b"title", b"author", b"comment", b"creation time", b"software", b"description",
                           b"source", b"device", b"location", b"date:create", b"date:modify"}:
                raise ExportBlocked(UNSUPPORTED)
        elif kind != b"tIME":
            raise ExportBlocked(UNSUPPORTED)
        pos = end
        if kind == b"IEND":
            if end != len(data):
                raise ExportBlocked(INVALID)
            return bytes(output)
    raise ExportBlocked(INVALID)


def jpeg_copy(data, exif):
    output = bytearray(data[:2])
    pos = 2
    while pos + 4 <= len(data) and data[pos] == 255:
        marker = data[pos+1]
        if marker == 0xda:
            # Entropy-coded bytes are stuffed. Reject late app segments and trailers.
            tail = data[pos:]
            if (tail.find(b"\xff\xd9") != len(tail)-2 or b"\xff\xfe" in tail
                    or any(bytes((255, n)) in tail for n in range(224, 240))):
                raise ExportBlocked(UNSUPPORTED)
            return bytes(output) + tail
        size = int.from_bytes(data[pos+2:pos+4], "big")
        end = pos + size + 2
        if size < 2 or end > len(data):
            raise ExportBlocked(INVALID)
        payload = data[pos+4:end]
        if marker == 0xe1 and payload.startswith(b"Exif\x00\x00"):
            if exif:
                replacement = exif.tobytes()
                output.extend(b"\xff\xe1" + pack(">H", len(replacement)+2) + replacement)
        elif marker == 0xfe:
            pass
        elif 224 <= marker <= 239:
            if not ((marker == 224 and payload.startswith(b"JFIF\x00") and len(payload) == 14)
                    or (marker == 226 and payload.startswith(b"ICC_PROFILE\x00"))
                    or (marker == 238 and payload.startswith(b"Adobe") and len(payload) == 12)):
                raise ExportBlocked(UNSUPPORTED)
            output.extend(data[pos:end])
        else:
            output.extend(data[pos:end])
        pos = end
    raise ExportBlocked(INVALID)


def process_image(data, ratio, mode):
    with Image.open(BytesIO(data), formats=["PNG", "JPEG"]) as image:
        if image.width * image.height > 25000000 or getattr(image, "is_animated", False):
            raise ExportBlocked(INVALID)
        image.load()
        metadata = image.info
        if any(word in str(value).lower() for value in (*image.getexif().values(), *metadata.values())
               if isinstance(value, str) for word in ("copyright", "©", "c2pa", "ai generated",
               "ai-generated", "generated by", "synthid", "digital source", "disclosure")):
            raise ExportBlocked(UNSUPPORTED)
        exif = technical_exif(image)
        fmt = image.format
        native = png_copy(data, exif) if fmt == "PNG" else jpeg_copy(data, exif)
        if ratio == "original":
            output = native
            dimensions = image.size
            report = "Native image · descriptive metadata checked · decoded pixels unchanged."
        else:
            if (image.mode not in ("RGB", "RGBA", "L", "LA", "P") or
                    (fmt == "PNG" and (data[24] > 8 or b"cICP" in data or "gamma" in metadata
                                        or "chromaticity" in metadata or "srgb" in metadata))):
                raise ExportBlocked("Use Original for this image color format.")
            src = ImageOps.exif_transpose(image)
            dimensions = frame_size(*src.size, ratio, mode)
            src = src.convert("RGBA" if fmt == "PNG" else "RGB")
            if mode == "crop":
                rendered = ImageOps.fit(src, dimensions, method=Image.Resampling.LANCZOS)
            else:
                src.thumbnail(dimensions, Image.Resampling.LANCZOS)
                rendered = Image.new(src.mode, dimensions, "black")
                rendered.paste(src, ((dimensions[0]-src.width)//2, (dimensions[1]-src.height)//2))
            rendered.info.clear()
            exif.pop(274, None)
            stream = BytesIO()
            rendered.save(stream, format=fmt, quality=97, subsampling=0,
                          icc_profile=metadata.get("icc_profile"), exif=exif.tobytes() if exif else b"")
            output = stream.getvalue()
            report = "Reframed image · descriptive metadata checked · original retained."
        if len(output) > MAX_VIDEO_BYTES:
            raise ExportBlocked("The processed copy exceeds the 25 MiB development limit.")
        with Image.open(BytesIO(output), formats=[fmt]) as check:
            check.load()
            if (check.size != dimensions or check.info.get("icc_profile") != metadata.get("icc_profile")
                    or check.getexif().get(274, 1) != exif.get(274, 1)):
                raise ExportBlocked(INVALID)
            if ratio == "original" and (image.mode != check.mode or image.tobytes() != check.tobytes()):
                raise ExportBlocked(INVALID)
        return output, dict(mime=Image.MIME[fmt], width=dimensions[0], height=dimensions[1], report=report)
