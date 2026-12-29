"""Fixed iPhone 17 Pro Max export profile (owner revision v1.14).

Every processed export copy carries the same deterministic device profile.
Originals in private storage are never modified. The capture timestamp is the
local export time, never randomized. Field layout mirrors an iPhone 16 Pro Max
sample with the model, lens and OS version updated for the export profile.
"""
from django.utils import timezone
from PIL import Image, TiffImagePlugin

MAKE = "Apple"
MODEL = "iPhone 17 Pro Max"
SOFTWARE = "27.2.1"
LENS = "iPhone 17 Pro Max back triple camera 6.765mm f/1.78"

APPLE_KEYS = (
    "com.apple.quicktime.make",
    "com.apple.quicktime.model",
    "com.apple.quicktime.software",
    "com.apple.quicktime.creationdate",
    "com.apple.quicktime.full-frame-rate-playback-intent",
)


def export_time(when=None):
    return timezone.localtime(when or timezone.now())


def _offset(when):
    value = when.strftime("%z")
    return value[:3] + ":" + value[3:]


def quicktime_metadata(when=None):
    """Apple QuickTime metadata keys for MP4 exports."""
    when = export_time(when)
    return {
        "com.apple.quicktime.make": MAKE,
        "com.apple.quicktime.model": MODEL,
        "com.apple.quicktime.software": SOFTWARE,
        "com.apple.quicktime.creationdate": when.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "com.apple.quicktime.full-frame-rate-playback-intent": "1",
    }


def iphone_exif(width, height, when=None):
    """EXIF for a processed JPEG export copy."""
    when = export_time(when)
    stamp = when.strftime("%Y:%m:%d %H:%M:%S")
    offset = _offset(when)
    subsec = when.strftime("%f")[:3]
    rational = TiffImagePlugin.IFDRational
    exif = Image.Exif()
    exif[271] = MAKE
    exif[272] = MODEL
    exif[274] = 1
    exif[282] = rational(72, 1)
    exif[283] = rational(72, 1)
    exif[296] = 2
    exif[305] = SOFTWARE
    exif[306] = stamp
    exif[316] = MODEL
    exif[531] = 1
    exif[34665] = {
        33434: rational(1, 90),
        33437: rational(178, 100),
        34850: 2,
        34855: 160,
        36864: b"0232",
        36867: stamp,
        36868: stamp,
        36880: offset,
        36881: offset,
        36882: offset,
        37121: b"\x01\x02\x03\x00",
        37377: rational(6491089, 1000000),
        37378: rational(1663754, 1000000),
        37379: rational(3196570, 1000000),
        37380: rational(0, 1),
        37383: 5,
        37385: 16,
        37386: rational(6765, 1000),
        37396: (width // 2, height // 2, round(width * 0.55), round(height * 0.44)),
        37521: subsec,
        37522: subsec,
        40960: b"0100",
        40961: 65535,
        40962: width,
        40963: height,
        41495: 2,
        41729: b"\x01",
        41986: 0,
        41987: 0,
        41989: 24,
        41990: 0,
        42034: (rational(222, 100), rational(1566, 100), rational(178, 100), rational(28, 10)),
        42035: MAKE,
        42036: LENS,
        42080: 2,
    }
    return exif
