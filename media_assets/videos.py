"""Local, bounded inspection of source clips. Never send media to a provider."""
import json
from pathlib import Path
import re
import subprocess
import tempfile

from .images import InvalidImage
from .storage import MAX_VIDEO_BYTES, StorageError


def inspect_video(upload):
    name = Path(upload.name)
    if name.suffix.lower() != ".mp4" or upload.content_type != "video/mp4":
        raise InvalidImage("Choose an MP4 video with a matching file type.")
    if not 0 < upload.size <= MAX_VIDEO_BYTES:
        raise InvalidImage("Choose a video up to 25 MiB.")
    data = upload.read(MAX_VIDEO_BYTES + 1)
    if len(data) != upload.size or data[4:8] != b"ftyp" or data[8:12] == b"qt  ":
        raise InvalidImage("Choose an intact MP4 video.")
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "clip.mp4"
        path.write_bytes(data)
        options = ["-v", "error", "-max_alloc", "67108864", "-protocol_whitelist", "file",
                   "-f", "mov", "-enable_drefs", "0", "-max_streams", "2", "-threads", "2"]
        try:
            probe = subprocess.run(["ffprobe", *options, "-show_entries",
                "stream=codec_type,codec_name,width,height,pix_fmt,duration,nb_frames:format=duration",
                "-of", "json", str(path)], capture_output=True, check=True, timeout=6, env={})
            info = json.loads(probe.stdout)
            streams = info["streams"]
            video, = [s for s in streams if s["codec_type"] == "video"]
            width, height = video["width"], video["height"]
            duration = float(info["format"]["duration"])
            if (video["codec_name"] not in ("h264", "vp9") or video["pix_fmt"] != "yuv420p"
                    or any(s["codec_type"] != "video" and s["codec_name"] != "aac" for s in streams)
                    or not 0 < duration <= 120 or not 0 < float(video["duration"]) <= 120
                    or ("nb_frames" in video and not 1 < int(video["nb_frames"]) <= 7200)
                    or min(width, height) <= 0 or max(width, height) > 1920 or width * height > 2073600):
                raise InvalidImage("Use H.264 or VP9 MP4 (4:2:0), optional AAC, up to 1080p, 120 seconds and 7,200 frames.")
            result = subprocess.run(["ffmpeg", "-nostdin", "-xerror", *options, "-i", str(path),
                "-map", "0:v", "-map", "0:a?", "-fps_mode", "passthrough", "-frames:v", "7201",
                "-progress", "pipe:1", "-f", "null", "-"],
                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=True, timeout=25, env={})
            frames = re.findall(rb"^frame=(\d+)", result.stdout, re.M)
            if not frames or not 2 <= int(frames[-1]) <= 7200:
                raise ValueError
        except OSError as exc:
            raise StorageError from exc
        except (ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
            raise InvalidImage("Video validation failed. Try a shorter, undamaged H.264 or VP9 MP4.") from exc
    stem = re.sub(r"[^a-zA-Z0-9 _-]", "_", name.stem)[:80].strip() or "video"
    return data, stem + ".mp4", "video/mp4", width, height, max(1, round(duration * 1000))


def sample_clip(color="blue"):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "sample.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
            "testsrc2=size=480x270:rate=24:duration=4", "-vf", f"drawbox=w=100:h=20:c={color}:t=fill",
            "-c:v", "libx264", "-threads", "2", "-movflags", "faststart", str(path)],
            capture_output=True, check=True, timeout=10, env={})
        return path.read_bytes()
