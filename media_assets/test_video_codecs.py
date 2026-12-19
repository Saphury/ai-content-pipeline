import subprocess
import tempfile
from pathlib import Path

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase

from .images import InvalidImage
from .videos import inspect_video


def clip(codec, source="testsrc2=size=180x320:rate=12:duration=1"):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "clip.mp4"
        subprocess.run([
            "ffmpeg", "-v", "error", "-f", "lavfi", "-i",
            source, "-c:v", codec,
            "-threads", "2", "-movflags", "frag_keyframe+empty_moov", str(path),
        ], check=True, timeout=10, env={})
        return SimpleUploadedFile(path.name, path.read_bytes(), "video/mp4")


class SourceVideoTests(SimpleTestCase):
    def test_vp9_preserves_original(self):
        upload = clip("libvpx-vp9")
        original = upload.read()
        upload.seek(0)
        self.assertEqual(inspect_video(upload), (original, "clip.mp4", "video/mp4", 180, 320, 1000))

    def test_mpeg4_part_two_still_rejected(self):
        with self.assertRaises(InvalidImage):
            inspect_video(clip("mpeg4"))

    def test_fragmented_clip_over_frame_limit(self):
        upload = clip("libx264", "color=size=16x16:rate=100:duration=73")
        with self.assertRaises(InvalidImage):
            inspect_video(upload)
