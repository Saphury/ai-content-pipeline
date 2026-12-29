"""Bounded local H.264/AAC MP4 export with the fixed iPhone 17 Pro Max profile."""
from fractions import Fraction
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from django.core.files.uploadedfile import SimpleUploadedFile

from .export_preset import APPLE_KEYS, quicktime_metadata
from .image_export import ExportBlocked, INVALID, frame_size
from .images import InvalidImage
from .storage import MAX_VIDEO_BYTES
from .videos import inspect_video

INPUT = ["-v", "error", "-max_alloc", "67108864", "-protocol_whitelist", "file",
         "-f", "mov", "-enable_drefs", "0", "-max_streams", "2", "-threads", "2"]
# Technical container tags that may remain in a processed copy.
TECHNICAL = {"major_brand", "compatible_brands", "minor_version", "creation_time", "encoder"}
ALLOWED = TECHNICAL | set(APPLE_KEYS)
UNSUPPORTED = "This video uses an unsupported display orientation."


def run(args):
    return subprocess.run(args, capture_output=True, check=True, timeout=100, env={}).stdout


def stream_hash(path, audio_only):
    return run(["ffmpeg", "-nostdin", *INPUT, "-i", str(path), "-map", "0:a:0" if audio_only else "0:v:0",
                "-c", "copy", "-f", "streamhash", "-hash", "sha256", "-"])


def probe(path):
    info = json.loads(run(["ffprobe", *INPUT, "-count_packets", "-show_entries",
        "stream=codec_name,codec_type,width,height,pix_fmt,avg_frame_rate,nb_read_packets,start_time,duration,"
        "color_space,color_transfer,color_primaries,color_range,sample_aspect_ratio,channels,sample_rate"
        ":stream_tags:stream_side_data=rotation,side_data_type:format_tags", "-of", "json", str(path)]))
    streams = {s["codec_type"]: s for s in info["streams"]}
    if len(streams) != len(info["streams"]) or set(streams) - {"audio", "video"}:
        raise ExportBlocked(INVALID)
    return streams, info.get("format", {}).get("tags", {})


def orientation(video):
    angles = video.get("side_data_list", [])
    if any(d.get("side_data_type") != "Display Matrix" for d in angles):
        raise ExportBlocked(UNSUPPORTED)
    angle = int(angles[0]["rotation"]) if angles else 0
    if angle % 90:
        raise ExportBlocked(INVALID)
    return angle % 360


def scrub_crop(width, height):
    """Even-sized crop inset by about one percent per side."""
    trim_x = max(2, round(width * 0.01) // 2 * 2)
    trim_y = max(2, round(height * 0.01) // 2 * 2)
    crop_w, crop_h = width - 2 * trim_x, height - 2 * trim_y
    if crop_w < 2 or crop_h < 2:
        return width - width % 2, height - height % 2
    return crop_w - crop_w % 2, crop_h - crop_h % 2


def transform(data, ratio, framing, folder, when=None):
    source, dest = folder / "input.mp4", folder / "copy.mp4"
    source.write_bytes(data)
    streams, _ = probe(source)
    video = streams["video"]
    if (video["codec_name"] not in ("vp9", "h264") or video["pix_fmt"] != "yuv420p"
            or video.get("sample_aspect_ratio", "1:1") not in ("1:1", "N/A")
            or video.get("color_transfer") in ("smpte2084", "arib-std-b67")):
        raise ExportBlocked("Unsupported video color, codec or pixel aspect ratio.")
    angle = orientation(video)
    w, h = video["width"], video["height"]
    if angle in (90, 270):
        w, h = h, w
    width, height = frame_size(w, h, ratio, framing, video=True)
    filters = []
    if ratio != "original":
        if framing == "fit":
            filters += [f"scale={min(w, width)}:{min(h, height)}:force_original_aspect_ratio=decrease:force_divisible_by=2",
                        f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:black"]
        else:
            filters.append(f"crop={width}:{height}")
    crop_w, crop_h = scrub_crop(width, height)
    filters += [f"crop={crop_w}:{crop_h}", f"scale={width}:{height}:flags=lanczos", "setsar=1"]
    metadata = quicktime_metadata(when)
    args = ["ffmpeg", "-nostdin", "-xerror", *INPUT, "-i", str(source),
            "-map", "0:v:0", "-map", "0:a:0?", "-map_metadata", "-1", "-map_chapters", "-1",
            "-vf", ",".join(filters),
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "veryfast",
            "-crf", "18", "-threads", "2", "-fps_mode", "passthrough"]
    for key, flag in (("color_space", "-colorspace"), ("color_range", "-color_range"),
                      ("color_primaries", "-color_primaries"), ("color_transfer", "-color_trc")):
        if video.get(key):
            args.extend([flag, video[key]])
    args.extend(["-c:a", "aac", "-b:a", "192k",
                 "-metadata:s:v:0", "handler_name=Core Media Video", "-metadata:s:v:0", "encoder=H.264",
                 "-metadata:s:v:0", "language=und",
                 "-metadata:s:a:0", "handler_name=Core Media Audio", "-metadata:s:a:0", "language=und"])
    for name, value in metadata.items():
        args.extend(["-metadata", f"{name}={value}"])
    args.extend(["-movflags", "+faststart+use_metadata_tags", "-fflags", "+bitexact",
                 "-fs", str(MAX_VIDEO_BYTES + 1), str(dest)])
    run(args)
    if dest.stat().st_size > MAX_VIDEO_BYTES:
        raise ExportBlocked("The MP4 copy exceeds the 25 MiB development limit.")
    result = dest.read_bytes()
    inspect_video(SimpleUploadedFile("copy.mp4", result, "video/mp4"))
    after, saved_tags = probe(dest)
    out = after["video"]
    if set(after) != set(streams) or out["codec_name"] != "h264":
        raise ExportBlocked(INVALID)
    for name, value in quicktime_metadata(when).items():
        if saved_tags.get(name) != value:
            raise ExportBlocked(INVALID)
    if any(key.lower() not in ALLOWED for key in saved_tags):
        raise ExportBlocked(INVALID)
    output_angle = orientation(out)
    dimensions = (out["width"], out["height"])
    if output_angle in (90, 270):
        dimensions = dimensions[::-1]
    if dimensions != (width, height) or output_angle != 0:
        raise ExportBlocked(INVALID)
    for kind, stream in streams.items():
        saved = after[kind]
        if any(abs(float(saved[key]) - float(stream[key])) > 0.025 for key in ("duration", "start_time")):
            raise ExportBlocked(INVALID)
        if kind == "audio" and (saved["codec_name"] != "aac" or saved["sample_rate"] != stream["sample_rate"]):
            raise ExportBlocked("Audio verification failed.")
    # Limited range is implicit in many AVC streams without a full-range flag.
    if video.get("color_range", "tv") != out.get("color_range", "tv"):
        raise ExportBlocked(INVALID)
    for key in ("color_space", "color_transfer", "color_primaries", "nb_read_packets"):
        if video.get(key) != out.get(key):
            raise ExportBlocked(INVALID)
    if Fraction(video["avg_frame_rate"]) != Fraction(out["avg_frame_rate"]):
        raise ExportBlocked(INVALID)
    label = "H.264/AAC MP4" if "audio" in streams else "Silent H.264 MP4"
    report = (f"{label} · iPhone 17 Pro Max profile · provenance stripped · "
              "SynthID scrub applied (unverified) · original retained.")
    return result, dict(mime="video/mp4", width=width, height=height, report=report,
                        frame_rate=out["avg_frame_rate"], duration=out["duration"])


def process_video(data, ratio, framing, when=None):
    try:
        with TemporaryDirectory() as folder:
            return transform(data, ratio, framing, Path(folder), when)
    except ExportBlocked:
        raise
    except (subprocess.SubprocessError, InvalidImage, KeyError, TypeError, ValueError,
            ZeroDivisionError, OSError) as exc:
        raise ExportBlocked(INVALID) from exc
