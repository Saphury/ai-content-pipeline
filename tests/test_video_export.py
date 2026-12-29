from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from zoneinfo import ZoneInfo

from django.test import SimpleTestCase
from media_assets.test_video_codecs import clip
from media_assets.video_export import ALLOWED, ExportBlocked, orientation, probe, process_video, run

WHEN = datetime(2026, 12, 29, 12, 30, tzinfo=ZoneInfo("America/New_York"))


def tagged(folder, *tags):
    path = folder / "original.mp4"
    run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=320x180:rate=24:duration=1",
         "-f", "lavfi", "-i", "sine=frequency=440:duration=1", "-c:v", "libx264", "-threads", "2",
         "-c:a", "aac", "-movflags", "+use_metadata_tags", *tags, str(path)])
    return path.read_bytes()


class VideoExport(SimpleTestCase):
    def test_export_profile_and_provenance_removal(self):
        with TemporaryDirectory() as folder:
            path = Path(folder)
            data = tagged(path, "-metadata", "title=Private title", "-metadata", "AIGC=synthetic",
                          "-metadata", "description=AIGC disclosure",
                          "-metadata", "comment=c2pa jumbf manifeststore",
                          "-metadata", "com.apple.quicktime.location.ISO6709=+12.345-123.45/",
                          "-metadata", "unknown_label=test")
            for ratio, mode, expected in (("original", "fit", (320, 180)), ("9:16", "fit", (324, 576)),
                                          ("4:5", "crop", (144, 180))):
                result, info = process_video(data, ratio, mode, WHEN)
                self.assertEqual((info["width"], info["height"]), expected)
                self.assertEqual(info["mime"], "video/mp4")
                self.assertNotIn(b"Private title", result)
                self.assertNotIn(b"12.345", result)
                dest = path / "result.mp4"
                dest.write_bytes(result)
                streams, tags = probe(dest)
                self.assertEqual(streams["audio"]["codec_name"], "aac")
                self.assertEqual(streams["video"]["codec_name"], "h264")
                self.assertEqual(streams["video"]["avg_frame_rate"], "24/1")
                self.assertLess(result.index(b"moov"), result.index(b"mdat"))
                self.assertEqual(tags["com.apple.quicktime.make"], "Apple")
                self.assertEqual(tags["com.apple.quicktime.model"], "iPhone 17 Pro Max")
                self.assertEqual(tags["com.apple.quicktime.software"], "27.2.1")
                self.assertEqual(tags["com.apple.quicktime.creationdate"], "2026-12-29T12:30:00-0500")
                self.assertEqual(tags["com.apple.quicktime.full-frame-rate-playback-intent"], "1")
                self.assertEqual(streams["video"]["tags"]["handler_name"], "Core Media Video")
                self.assertEqual(streams["video"]["tags"]["encoder"], "H.264")
                self.assertEqual(streams["audio"]["tags"]["handler_name"], "Core Media Audio")
                self.assertLessEqual({key.lower() for key in tags}, ALLOWED)
                for leftover in ("AIGC", "title", "description", "comment", "unknown_label",
                                 "com.apple.quicktime.location.ISO6709"):
                    self.assertNotIn(leftover, tags)
            first, _ = process_video(data, "original", "fit", WHEN)
            again, _ = process_video(data, "original", "fit", WHEN)
            self.assertEqual(first, again)

    def test_fragmented_vp9_without_audio(self):
        data = clip("libvpx-vp9").read()
        result, info = process_video(data, "original", "fit", WHEN)
        self.assertEqual(info["frame_rate"], "12/1")
        with TemporaryDirectory() as folder:
            dest = Path(folder) / "result.mp4"
            dest.write_bytes(result)
            streams, tags = probe(dest)
            self.assertEqual(streams["video"]["codec_name"], "h264")
            self.assertNotIn("audio", streams)
            self.assertEqual(tags["com.apple.quicktime.model"], "iPhone 17 Pro Max")

    def test_rotated_video_is_baked_upright(self):
        with TemporaryDirectory() as folder:
            path = Path(folder)
            plain, rotated = path / "plain.mp4", path / "rotated.mp4"
            run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=320x180:rate=24:duration=1",
                 "-c:v", "libx264", "-threads", "2", str(plain)])
            run(["ffmpeg", "-v", "error", "-display_rotation", "90", "-i", str(plain),
                 "-c", "copy", str(rotated)])
            result, info = process_video(rotated.read_bytes(), "original", "fit", WHEN)
            self.assertEqual((info["width"], info["height"]), (180, 320))
            dest = path / "result.mp4"
            dest.write_bytes(result)
            streams, tags = probe(dest)
            self.assertEqual((streams["video"]["width"], streams["video"]["height"]), (180, 320))
            self.assertEqual(orientation(streams["video"]), 0)
            self.assertEqual(tags["com.apple.quicktime.model"], "iPhone 17 Pro Max")

    def test_damaged_video_blocked(self):
        for invalid in (b"damaged", b""):
            with self.assertRaises(ExportBlocked):
                process_video(invalid, "original", "fit", WHEN)
