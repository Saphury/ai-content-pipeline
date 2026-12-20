"""Bounded local MP4 remux or phone-compatible H.264 derivative."""
from fractions import Fraction
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from django.core.files.uploadedfile import SimpleUploadedFile

from .image_export import ExportBlocked, INVALID, UNSUPPORTED, check_descriptive, frame_size
from .images import InvalidImage
from .storage import MAX_VIDEO_BYTES
from .videos import inspect_video

INPUT = ["-v", "error", "-max_alloc", "67108864", "-protocol_whitelist", "file",
         "-f", "mov", "-enable_drefs", "0", "-max_streams", "2", "-threads", "2"]
TECHNICAL = {"major_brand", "compatible_brands", "minor_version", "language", "vendor_id", "handler_name"}
KEEP = {"aigc", "copyright", "license", "disclosure", "ai_generated"}
DESCRIPTIVE = {"title", "artist", "author", "comment", "description", "creation_time", "date",
               "location", "location-eng", "encoder", "decoder", "make", "model", "software",
               "album", "album_artist", "genre", "synopsis", "keywords", "timecode",
               "com.apple.quicktime.location.iso6709", "com.apple.quicktime.make",
               "com.apple.quicktime.model", "com.apple.quicktime.creationdate",
               "com.apple.quicktime.software", "com.apple.quicktime.location.accuracy.horizontal"}


def run(args):
    return subprocess.run(args, capture_output=True, check=True, timeout=100, env={}).stdout


def probe(path):
    info = json.loads(run(["ffprobe", *INPUT, "-count_packets", "-show_entries",
        "stream=codec_name,codec_type,width,height,pix_fmt,avg_frame_rate,nb_read_packets,start_time,duration,"
        "color_space,color_transfer,color_primaries,color_range,sample_aspect_ratio,channels,sample_rate"
        ":stream_tags:stream_side_data=rotation,side_data_type:format_tags", "-of", "json", str(path)]))
    streams = {s["codec_type"]: s for s in info["streams"]}
    if len(streams) != len(info["streams"]) or set(streams) - {"audio", "video"}:
        raise ExportBlocked(INVALID)
    return streams, info.get("format", {}).get("tags", {})


def tags_to_remove(tags, stream=False):
    remove = []
    for key, value in tags.items():
        label = key.lower()
        if label in TECHNICAL:
            continue
        if label in KEEP and not stream:
            continue
        if label not in DESCRIPTIVE:
            raise ExportBlocked(UNSUPPORTED)
        check_descriptive(value)
        remove.append(key)
    return remove


def orientation(video):
    angles = video.get("side_data_list", [])
    if any(d.get("side_data_type") != "Display Matrix" for d in angles):
        raise ExportBlocked(UNSUPPORTED)
    angle = int(angles[0]["rotation"]) if angles else 0
    if angle % 90:
        raise ExportBlocked(INVALID)
    return angle % 360


def stream_hash(path, audio_only):
    return run(["ffmpeg", "-nostdin", *INPUT, "-i", str(path), "-map", "0:a:0" if audio_only else "0:v:0",
                "-c", "copy", "-f", "streamhash", "-hash", "sha256", "-"])


def transform(data, ratio, framing, folder):
    if any(marker in data.lower() for marker in (b"c2pa", b"jumb", b"<x:xmpmeta", b"manifeststore")):
        raise ExportBlocked(UNSUPPORTED)
    source, dest = folder / "input.mp4", folder / "copy.mp4"
    source.write_bytes(data)
    streams, tags = probe(source)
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
    copy = ratio == "original" and video["codec_name"] == "h264"
    args = ["ffmpeg", "-nostdin", "-xerror", *INPUT, "-i", str(source),
            "-map", "0:v:0", "-map", "0:a:0?", "-map_metadata", "0", "-map_chapters", "-1"]
    for name in tags_to_remove(tags):
        args.extend(["-metadata", name + "="])
    for kind, stream in streams.items():
        for name in tags_to_remove(stream.get("tags", {}), stream=True):
            args.extend(["-metadata:s:" + kind[0], name + "="])
        args.extend(["-metadata:s:" + kind[0], "handler_name=" + kind.capitalize() + "Handler"])
    if copy:
        args.extend(["-c:v", "copy"])
    else:
        if ratio != "original":
            if framing == "fit":
                filters = (f"scale={min(w,width)}:{min(h,height)}:force_original_aspect_ratio=decrease:force_divisible_by=2,"
                           f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:black,setsar=1")
            else:
                filters = f"crop={width}:{height},setsar=1"
            args.extend(["-vf", filters])
        for key, flag in (("color_space", "-colorspace"), ("color_range", "-color_range"),
                          ("color_primaries", "-color_primaries"), ("color_transfer", "-color_trc")):
            if video.get(key):
                args.extend([flag, video[key]])
        args.extend(["-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "veryfast",
                     "-crf", "16", "-threads", "2", "-fps_mode", "passthrough"])
    args.extend(["-c:a", "copy", "-movflags", "+faststart+use_metadata_tags",
                 "-fflags", "+bitexact", "-fs", str(MAX_VIDEO_BYTES+1), str(dest)])
    run(args)
    if dest.stat().st_size > MAX_VIDEO_BYTES:
        raise ExportBlocked("The MP4 copy exceeds the 25 MiB development limit.")
    result = dest.read_bytes()
    inspect_video(SimpleUploadedFile("copy.mp4", result, "video/mp4"))
    after, saved_tags = probe(dest)
    out = after["video"]
    if set(after) != set(streams) or out["codec_name"] != "h264":
        raise ExportBlocked(INVALID)
    if any(saved_tags.get(k) != v for k, v in tags.items() if k.lower() in KEEP):
        raise ExportBlocked(UNSUPPORTED)
    if any(k.lower() in DESCRIPTIVE - {"encoder"} for k in saved_tags):
        raise ExportBlocked(INVALID)
    output_angle = orientation(out)
    dimensions = (out["width"], out["height"])
    if output_angle in (90, 270):
        dimensions = dimensions[::-1]
    if dimensions != (width, height) or output_angle != (angle if copy else 0):
        raise ExportBlocked(INVALID)
    for kind, stream in streams.items():
        saved = after[kind]
        if any(abs(float(saved[key]) - float(stream[key])) > 0.025 for key in ("duration", "start_time")):
            raise ExportBlocked(INVALID)
        if kind == "audio" and (saved["codec_name"] != "aac" or
                stream_hash(source, True) != stream_hash(dest, True)):
            raise ExportBlocked("Audio verification failed.")
    if copy and stream_hash(source, False) != stream_hash(dest, False):
        raise ExportBlocked(INVALID)
    # Limited range is implicit in many AVC streams without a full-range flag.
    if video.get("color_range", "tv") != out.get("color_range", "tv"):
        raise ExportBlocked(INVALID)
    for key in ("color_space", "color_transfer", "color_primaries", "nb_read_packets"):
        if video.get(key) != out.get(key):
            raise ExportBlocked(INVALID)
    if Fraction(video["avg_frame_rate"]) != Fraction(out["avg_frame_rate"]):
        raise ExportBlocked(INVALID)
    report = "H.264 stream copied." if copy else "H.264 video encoded for compatibility or framing."
    if "audio" in streams:
        report += " AAC audio verified."
    if any(key.lower() == "aigc" for key in tags):
        report += " AIGC label retained."
    return result, dict(mime="video/mp4", width=width, height=height, report=report,
                        frame_rate=out["avg_frame_rate"], duration=out["duration"])


def process_video(data, ratio, framing):
    try:
        with TemporaryDirectory() as folder:
            return transform(data, ratio, framing, Path(folder))
    except ExportBlocked:
        raise
    except (subprocess.SubprocessError, InvalidImage, KeyError, TypeError, ValueError,
            ZeroDivisionError, OSError) as exc:
        raise ExportBlocked(INVALID) from exc
