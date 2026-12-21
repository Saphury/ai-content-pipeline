"""Transient analysis input only. Never replace the original."""
from pathlib import Path
from tempfile import TemporaryDirectory
from subprocess import SubprocessError

from .video_export import INPUT, orientation, probe, run, stream_hash

INLINE_BYTES = 6_000_000


def video_input(data):
    if len(data) <= INLINE_BYTES:
        return data
    try:
        with TemporaryDirectory() as temp:
            source, target = (Path(temp) / name for name in ("in.mp4", "out.mp4"))
            source.write_bytes(data)
            before, _ = probe(source)
            run(["ffmpeg", "-nostdin", *INPUT, "-noautorotate", "-i", str(source),
                 "-map", "0:v:0", "-map", "0:a:0?", "-c:a", "copy", "-c:v", "libx264",
                 "-threads", "2", "-preset", "veryfast", "-crf", "22", "-maxrate", "1800k",
                 "-bufsize", "1800k", "-fps_mode", "passthrough", "-map_metadata", "-1",
                 "-fs", str(INLINE_BYTES + 1), str(target)])
            after, _ = probe(target)
            if (target.stat().st_size > INLINE_BYTES or set(before) != set(after)
                    or orientation(before["video"]) != orientation(after["video"])
                    or ("audio" in before and stream_hash(source, True) != stream_hash(target, True))):
                raise ValueError("Analysis copy failed integrity check.")
            for kind, stream in before.items():
                other = after[kind]
                if (any(stream.get(k) != other.get(k) for k in
                        ("nb_read_packets", "width", "height", "channels", "sample_rate"))
                        or any(abs(float(stream[k]) - float(other[k])) > 0.025
                               for k in ("start_time", "duration"))):
                    raise ValueError("Analysis copy changed timing or stream properties.")
            return target.read_bytes()
    except (OSError, SubprocessError, KeyError) as exc:
        raise ValueError("Cannot prepare analysis copy.") from exc
