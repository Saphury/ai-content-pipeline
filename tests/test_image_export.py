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

    def test_all_jpeg_comments_checked_including_hidden_earlier_comment(self):
        def comment(body):
            return b"\xff\xfe" + (len(body)+2).to_bytes(2, "big") + body

        jpeg = picture("JPEG")
        private = comment(b"private device info")
        cleaned, _ = process_image(jpeg[:2] + private + jpeg[2:], "original", "fit")
        self.assertEqual(cleaned, jpeg)
        for label in (b"AIGC", b"Copyright", "AI generated".encode("utf-16le"), b"Content Credentials"):
            with self.assertRaises(ExportBlocked):
                process_image(jpeg[:2]+comment(label)+private+jpeg[2:], "original", "fit")

    def test_only_recognized_private_xmp_and_iptc_are_cleaned(self):
        from media_assets.image_export import XMP_HEADER
        jpeg = picture("JPEG")

        def segment(marker, body):
            return bytes([255, marker]) + (len(body)+2).to_bytes(2, "big") + body

        def iptc(key):
            body = bytes([28, 2, key, 0, 4]) + b"Rome"
            return segment(237, b"Photoshop 3.0\x008BIM\x04\x04\x00\x00"+len(body).to_bytes(4,"big")+body+b"\x00")

        xml = (b'<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">'
               b'<rdf:Description xmlns:t="http://ns.adobe.com/tiff/1.0/" t:Artist="Private"/>'
               b'</rdf:RDF>')
        private = jpeg[:2]+segment(225, XMP_HEADER+xml)+iptc(90)+jpeg[2:]
        result, _ = process_image(private, "original", "fit")
        self.assertEqual(result, jpeg)
        for protected in (iptc(116), segment(225, XMP_HEADER+xml.replace(b"Artist", b"Copyright")),
                          segment(225, XMP_HEADER+b"<!DOCTYPE x>"+xml)):
            with self.assertRaises(ExportBlocked):
                process_image(jpeg[:2]+protected+jpeg[2:], "original", "fit")
