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
