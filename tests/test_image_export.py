from io import BytesIO
from django.test import SimpleTestCase
from PIL import Image, PngImagePlugin

from media_assets.image_export import ExportBlocked, process_image
from .test_media import picture


class ImageExport(SimpleTestCase):
    def test_orientation_and_native_pixels(self):
        for fmt in ("JPEG", "PNG"):
            image = Image.new("RGB", (320, 160), "purple")
            image.putpixel((0, 0), (255, 255, 255))
            metadata = Image.Exif()
            metadata[274] = 6
            metadata[315] = "Private name"
            metadata[272] = "Camera model"
            source = BytesIO()
            image.save(source, format=fmt, exif=metadata, icc_profile=b"sample-profile")
            original = source.getvalue()
            result, info = process_image(original, "original", "fit")
            self.assertNotIn(b"Private name", result)
            self.assertNotIn(b"Camera model", result)
            with Image.open(BytesIO(result)) as check:
                self.assertEqual(check.getexif()[274], 6)
                self.assertEqual(check.info["icc_profile"], b"sample-profile")
                self.assertEqual(check.tobytes(), Image.open(BytesIO(original)).tobytes())
            for ratio in ("9:16", "4:5", "1:1", "16:9"):
                x, y = map(int, ratio.split(":"))
                for framing in ("crop", "fit"):
                    output, info = process_image(original, ratio, framing)
                    self.assertEqual(info["width"] * y, info["height"] * x)
                    with Image.open(BytesIO(output)) as check:
                        self.assertEqual(check.getexif().get(274, 1), 1)
                        self.assertEqual(check.info["icc_profile"], b"sample-profile")

    def test_privacy_and_provenance(self):
        meta = PngImagePlugin.PngInfo()
        meta.add_text("Author", "Private author")
        meta.add_text("Comment", "Private comment", zip=True)
        data = picture(pnginfo=meta)
        output, _ = process_image(data, "original", "fit")
        self.assertFalse(Image.open(BytesIO(output)).info)
        for name in ("Copyright", "XML:com.adobe.xmp", "C2PA"):
            meta = PngImagePlugin.PngInfo()
            meta.add_text(name, "protected")
            with self.assertRaises(ExportBlocked):
                process_image(picture(pnginfo=meta), "original", "fit")
        with self.assertRaises(ExportBlocked):
            process_image(data + b"trailer", "original", "fit")
