"""Offline 15-second source with three spoken cues and changing motion."""
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory


def speech_clip():
    with TemporaryDirectory() as folder:
        path = Path(folder) / "speech.mp4"
        graph = (
            "testsrc2=size=1280x720:rate=24:duration=15,"
            "drawbox=w=360:h=180:color=red:t=fill:enable='lt(t,5)',"
            "drawbox=x=460:w=360:h=180:color=green:t=fill:enable='between(t,5,10)',"
            "drawbox=x=920:w=360:h=180:color=blue:t=fill:enable='gte(t,10)'[out0];"
            "flite=text='Start at the harbor':voice=slt[a];"
            "flite=text='Cross the bridge':voice=slt,adelay=6300[b];"
            "flite=text='Finish at the lighthouse':voice=slt,adelay=12300[c];"
            "[a][b][c]amix=inputs=3:normalize=0,apad=whole_dur=15[out1]"
        )
        run(["ffmpeg", "-v", "error", "-nostdin", "-f", "lavfi", "-i", graph,
             "-c:v", "libx264", "-threads", "2", "-preset", "veryfast", "-b:v", "13600k",
             "-maxrate", "13600k", "-minrate", "13600k", "-bufsize", "1360k",
             "-x264-params", "nal-hrd=cbr", "-c:a", "aac", "-ar", "16000", str(path)],
            timeout=45, check=True)
        return path.read_bytes()
