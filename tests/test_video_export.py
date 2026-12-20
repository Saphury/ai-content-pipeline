from pathlib import Path
from tempfile import TemporaryDirectory

from django.test import SimpleTestCase
from media_assets.test_video_codecs import clip
from media_assets.video_export import ExportBlocked, probe, process_video, run


def tagged(folder, *tags):
    path = folder / "original.mp4"
    run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=320x180:rate=24:duration=1",
         "-f", "lavfi", "-i", "sine=frequency=440:duration=1", "-c:v", "libx264", "-threads", "2",
         "-c:a", "aac", "-movflags", "+use_metadata_tags", *tags, str(path)])
    return path.read_bytes()


class VideoExport(SimpleTestCase):
    def test_privacy_audio_and_framing(self):
        with TemporaryDirectory() as folder:
            path = Path(folder)
            data = tagged(path, "-metadata", "title=Private title", "-metadata", "AIGC=synthetic",
                          "-metadata", "com.apple.quicktime.location.ISO6709=+12.345-123.45/")
            for ratio, mode, expected in (("original", "fit", (320, 180)), ("9:16", "fit", (324, 576)),
                                          ("4:5", "crop", (144, 180))):
                result, info = process_video(data, ratio, mode)
                self.assertEqual((info["width"], info["height"]), expected)
                self.assertNotIn(b"Private title", result)
                self.assertNotIn(b"12.345", result)
                dest = path / "result.mp4"
                dest.write_bytes(result)
                streams, tags = probe(dest)
                self.assertEqual(tags["AIGC"], "synthetic")
                self.assertEqual(streams["audio"]["codec_name"], "aac")
                self.assertEqual(streams["video"]["avg_frame_rate"], "24/1")
                self.assertLess(result.index(b"moov"), result.index(b"mdat"))

    def test_fragmented_vp9_without_audio(self):
        data = clip("libvpx-vp9").read()
        result, info = process_video(data, "original", "fit")
        self.assertEqual(info["frame_rate"], "12/1")
        with TemporaryDirectory() as folder:
            dest = Path(folder) / "result.mp4"
            dest.write_bytes(result)
            streams, _ = probe(dest)
            self.assertEqual(streams["video"]["codec_name"], "h264")
            self.assertNotIn("audio", streams)

    def test_guard_unknown_or_damaged_metadata(self):
        with TemporaryDirectory() as folder:
            data = tagged(Path(folder), "-metadata", "unknown_label=test")
            for invalid in (data, b"damaged", b"c2pa"):
                with self.assertRaises(ExportBlocked):
                    process_video(invalid, "original", "fit")

    def test_disclosure_in_descriptive_field_is_not_silently_removed(self):
        with TemporaryDirectory() as folder:
            data = tagged(Path(folder), "-metadata", "description=AIGC disclosure")
            with self.assertRaises(ExportBlocked):
                process_video(data, "original", "fit")
