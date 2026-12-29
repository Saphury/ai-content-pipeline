from datetime import datetime
from io import BytesIO
from zoneinfo import ZoneInfo

from django.test import SimpleTestCase
from PIL import Image, PngImagePlugin

from media_assets.image_export import ExportBlocked, process_image
from .test_media import picture

WHEN = datetime(2026, 12, 29, 12, 30, tzinfo=ZoneInfo("America/New_York"))


def with_exif(fmt, size=(320, 240), **metadata):
    image = Image.new("RGB", size, "purple")
    image.putpixel((0, 0), (255, 255, 255))
    source = BytesIO()
    image.save(source, format=fmt, icc_profile=b"sample-profile", **metadata)
    return source.getvalue()


def segment(marker, body):
    return bytes([255, marker]) + (len(body) + 2).to_bytes(2, "big") + body


class ImageExport(SimpleTestCase):
    def test_jpeg_output_carries_iphone_profile(self):
        metadata = Image.Exif()
        metadata[274] = 1
        metadata[315] = "Private name"
        metadata[272] = "Camera model"
        for fmt in ("JPEG", "PNG"):
            original = with_exif(fmt, exif=metadata)
            result, info = process_image(original, "original", "fit", WHEN)
            self.assertEqual(info["mime"], "image/jpeg")
            self.assertEqual((info["width"], info["height"]), (320, 240))
            self.assertNotIn(b"Private name", result)
            self.assertNotIn(b"Camera model", result)
            with Image.open(BytesIO(result)) as check:
                self.assertEqual(check.format, "JPEG")
                self.assertEqual(check.size, (320, 240))
                exif = check.getexif()
                self.assertEqual(exif[271], "Apple")
                self.assertEqual(exif[272], "iPhone 17 Pro Max")
                self.assertEqual(exif[305], "27.2.1")
                self.assertEqual(exif[306], "2026:12:29 12:30:00")
                self.assertEqual(exif[274], 1)
                self.assertEqual(exif[316], "iPhone 17 Pro Max")
                self.assertEqual(exif[531], 1)
                details = exif.get_ifd(34665)
                self.assertEqual(details[42036], "iPhone 17 Pro Max back triple camera 6.765mm f/1.78")
                self.assertEqual(details[42035], "Apple")
                self.assertEqual(details[36867], "2026:12:29 12:30:00")
                self.assertEqual(details[36880], "-05:00")
                self.assertEqual(details[34855], 160)
                self.assertEqual(details[40961], 65535)
                self.assertEqual(details[41989], 24)
                self.assertEqual(float(details[37386]), 6.765)
                self.assertEqual(float(details[33437]), 1.78)
                self.assertEqual(float(details[33434]), 1 / 90)
                self.assertEqual(details[37521], "000")
                self.assertEqual(tuple(details[37396]), (160, 120, 176, 106))
                self.assertEqual(tuple(float(v) for v in details[42034]), (2.22, 15.66, 1.78, 2.8))
                self.assertEqual((details[40962], details[40963]), (320, 240))
                self.assertEqual(check.info["icc_profile"], b"sample-profile")
                self.assertEqual(check.info["dpi"], (72, 72))
            again, _ = process_image(original, "original", "fit", WHEN)
            self.assertEqual(result, again)

    def test_orientation_is_baked_upright(self):
        metadata = Image.Exif()
        metadata[274] = 6
        original = with_exif("JPEG", exif=metadata)
        result, info = process_image(original, "original", "fit", WHEN)
        self.assertEqual((info["width"], info["height"]), (240, 320))
        with Image.open(BytesIO(result)) as check:
            self.assertEqual(check.size, (240, 320))
            self.assertEqual(check.getexif()[274], 1)

    def test_provenance_is_removed_not_blocked(self):
        meta = PngImagePlugin.PngInfo()
        meta.add_text("Author", "Private author")
        meta.add_text("Comment", "AI generated AIGC disclosure", zip=True)
        for name in ("XML:com.adobe.xmp", "C2PA", "Copyright", "parameters", "prompt", "workflow"):
            meta.add_text(name, "protected provenance c2pa trainedAlgorithmicMedia")
        data = picture(pnginfo=meta)
        output, info = process_image(data, "original", "fit", WHEN)
        self.assertEqual(info["mime"], "image/jpeg")
        lowered = output.lower()
        for marker in (b"private author", b"ai generated", b"c2pa", b"xmp", b"copyright",
                       b"parameters", b"trainedalgorithmicmedia", b"prompt", b"workflow"):
            self.assertNotIn(marker, lowered)
        with Image.open(BytesIO(output)) as check:
            self.assertEqual(check.format, "JPEG")
            self.assertEqual(check.getexif()[272], "iPhone 17 Pro Max")
            self.assertNotIn("parameters", check.info)

    def test_jpeg_provenance_segments_and_comments_are_removed(self):
        jpeg = picture("JPEG")
        xmp = b"http://ns.adobe.com/xap/1.0/\x00<x:xmpmeta>c2pa AI generated</x:xmpmeta>"
        iptc_body = bytes([28, 2, 116, 0, 4]) + b"AIge"
        iptc = b"Photoshop 3.0\x008BIM\x04\x04\x00\x00" + len(iptc_body).to_bytes(4, "big") + iptc_body + b"\x00"
        c2pa = b"c2pa\x00\x00\x00\x00jumb"
        junk = (segment(225, xmp) + segment(237, iptc) + segment(235, c2pa)
                + segment(254, b"AIGC Content Credentials") + segment(239, b"unknown app"))
        original = jpeg[:2] + junk + jpeg[2:]
        output, _ = process_image(original, "original", "fit", WHEN)
        lowered = output.lower()
        for marker in (b"c2pa", b"xmp", b"ai generated", b"content credentials", b"aigc", b"unknown app"):
            self.assertNotIn(marker, lowered)
        with Image.open(BytesIO(output)) as check:
            check.load()
            self.assertEqual(check.getexif()[271], "Apple")

    def test_aspect_ratios_and_alpha(self):
        original = with_exif("PNG")
        for ratio in ("9:16", "4:5", "1:1", "16:9"):
            x, y = map(int, ratio.split(":"))
            for framing in ("crop", "fit"):
                output, info = process_image(original, ratio, framing, WHEN)
                self.assertEqual(info["mime"], "image/jpeg")
                self.assertEqual(info["width"] * y, info["height"] * x)
                with Image.open(BytesIO(output)) as check:
                    self.assertEqual(check.format, "JPEG")
                    self.assertEqual(check.mode, "RGB")
                    self.assertEqual(check.size, (info["width"], info["height"]))
                    self.assertEqual(check.getexif()[274], 1)
        transparent = BytesIO()
        Image.new("RGBA", (40, 30), (0, 0, 0, 0)).save(transparent, format="PNG")
        output, info = process_image(transparent.getvalue(), "original", "fit", WHEN)
        with Image.open(BytesIO(output)) as check:
            self.assertEqual(check.mode, "RGB")
            self.assertLess(max(check.getpixel((20, 15))), 10)

    def test_scrub_changes_pixels_and_preserves_dimensions(self):
        source = Image.new("RGB", (160, 120))
        for x in range(160):
            for y in range(120):
                source.putpixel((x, y), ((x * 7) % 256, (y * 5) % 256, ((x + y) * 3) % 256))
        raw = BytesIO()
        source.save(raw, format="JPEG", quality=95)
        output, info = process_image(raw.getvalue(), "original", "fit", WHEN)
        self.assertEqual((info["width"], info["height"]), (160, 120))
        with Image.open(BytesIO(output)) as processed, Image.open(BytesIO(raw.getvalue())) as original:
            self.assertEqual(processed.size, original.size)
            self.assertNotEqual(processed.tobytes(), original.tobytes())

    def test_damaged_or_too_small_images_blocked(self):
        for invalid in (b"damaged", b"", picture("PNG", size=(6, 6))):
            with self.assertRaises(ExportBlocked):
                process_image(invalid, "9:16", "crop", WHEN)
