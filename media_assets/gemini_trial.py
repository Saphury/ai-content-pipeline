"""Offline preflight for a single synthetic still. No credentials or transport."""
from decimal import Decimal, ROUND_CEILING
from io import BytesIO

from PIL import Image, ImageDraw

from .gemini import image_request

ENDPOINT = "https://api.kie.ai/gemini/v1/models/gemini-3-8-flash:streamGenerateContent"


def trial_request():
    image = Image.new("RGB", (256, 192), "white")
    draw = ImageDraw.Draw(image)
    draw.ellipse((20, 46, 120, 146), fill="red")
    draw.rectangle((152, 60, 224, 132), fill="blue")
    buffer = BytesIO()
    image.save(buffer, "JPEG", quality=90)
    body = image_request(buffer.getvalue())
    body["generationConfig"] = {"thinkingConfig": {"includeThoughts": False, "thinkingLevel": "low"}}
    body["contents"][0]["parts"][0]["text"] += " Use at most 50 words."
    return ENDPOINT, body


def illustrative_usd(input_tokens, output_tokens):
    """Published token rates only. Never use as a reservation or confirmed bill."""
    if any(type(n) is not int or n < 0 for n in (input_tokens, output_tokens)):
        raise ValueError("Invalid token counts.")
    cost = (Decimal("0.225") * input_tokens + Decimal("1.125") * output_tokens) / 1_000_000
    return cost.quantize(Decimal("0.000001"), rounding=ROUND_CEILING)


def video_trial_request():
    """Generate only the fixed local fixture. Keep the answers out of the prompt."""
    from base64 import b64encode
    from pathlib import Path
    import subprocess
    from tempfile import TemporaryDirectory

    frames = bytearray()
    for i in range(72):
        frame = Image.new("RGB", (320, 240), "white" if i < 36 else "black")
        draw = ImageDraw.Draw(frame)
        if i < 36:
            x = 10 + 7 * i
            draw.ellipse((x, 90, x + 60, 150), fill="red")
        else:
            y = 14 + 4 * (i - 36)
            draw.rectangle((125, y, 195, y + 70), fill="yellow")
        frames.extend(frame.tobytes())
    with TemporaryDirectory() as folder:
        path = Path(folder) / "trial.mp4"
        subprocess.run([
            "ffmpeg", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
            "-s", "320x240", "-r", "12", "-i", "pipe:0", "-f", "lavfi", "-i",
            "flite=text='Seven green apples':voice=slt,adelay=500,apad",
            "-f", "lavfi", "-i", "sine=frequency=880:duration=0.6,adelay=4200",
            "-filter_complex", "[1:a][2:a]amix=inputs=2:duration=first[a]",
            "-map", "0:v", "-map", "[a]", "-t", "6", "-c:v", "libx264",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "16000", str(path)
        ], input=frames, check=True, timeout=15)
        data = path.read_bytes()
    if not 0 < len(data) <= 1024 * 1024:
        raise ValueError("Invalid fixture size.")
    parts = [{"text": "Describe the clip chronologically with approximate timestamps, shapes, "
                      "colors, motion directions and cuts. Transcribe any speech exactly and "
                      "identify other sounds. State uncertainty. Use under 120 words."},
             {"inline_data": {"mime_type": "video/mp4", "data": b64encode(data).decode("ascii")}}]
    return ENDPOINT, {"stream": True, "contents": [{"role": "user", "parts": parts}],
                      "generationConfig": {"thinkingConfig": {"includeThoughts": False,
                                                              "thinkingLevel": "low"}}}
