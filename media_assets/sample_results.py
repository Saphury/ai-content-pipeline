"""Small offline fixtures for the search planner. No external media or network."""
from datetime import timedelta

from django.utils import timezone


def instagram_samples(reels):
    for i, title in enumerate(("Coastal light", "Mountain trail", "Winter sun", "Forest walk")):
        yield dict(id=f"ig-{int(reels)}-{i}", caption=title, days=(1, 8, 31, 94)[i],
                   likesCount=(54, 230, 0, 163)[i], videoViewCount=(400, 3200, 900, None)[i] if reels else None,
                   type="Reel" if reels else ("Photo" if i % 2 == 0 else "Carousel"))


def tiktok_samples():
    for i, title in enumerate(("Lake reflections", "Sunset ridge", "First light", "Alpine views")):
        yield dict(id=f"tt-{i}", text=title, days=(0, 5, 17, 61)[i],
                   diggCount=(103, 900, 400, 89)[i], playCount=(700, None, 2100, None)[i],
                   isSlideshow=bool(i % 2))


def preview(values):
    today = timezone.localdate()
    window = values["window"]
    if window == "custom":
        first, last = values["start"], values["end"]
    else:
        first = today - timedelta(days=int(window) - 1) if window != "all" else None
        last = today

    tik = values["feed"] == "tiktok"
    samples = tiktok_samples() if tik else instagram_samples(values["feed"] == "reels")
    rows = []
    for item in samples:
        if tik and values["limit"] == 1 and item["isSlideshow"] != ("/photo/" in values["target"]):
            continue
        kind = ("Photo post" if item["isSlideshow"] else "Video") if tik else item["type"]
        rows.append(dict(id=item["id"], title=item["text" if tik else "caption"], kind=kind,
                         recent=today - timedelta(days=item["days"]),
                         likes=item["diggCount" if tik else "likesCount"],
                         views=item["playCount" if tik else "videoViewCount"],
                         frames=(1, 2, 3) if kind in ("Carousel", "Photo post") else (1,)))
        if len(rows) == values["limit"]:
            break
    rows = [row for row in rows if (not first or first <= row["recent"]) and row["recent"] <= last]
    key = values["sort"]
    rows.sort(key=lambda row: (row[key] is not None, row[key]), reverse=True)
    return rows


def sample_files(rows):
    """Use deterministic local media so repeat imports hit the normal fingerprint check."""
    from hashlib import sha256
    from io import BytesIO
    from django.core.files.uploadedfile import SimpleUploadedFile
    from PIL import Image, ImageDraw
    from .videos import sample_clip

    for row in rows:
        for frame in row["frames"]:
            name = f'simulated-{row["id"]}-{frame}'
            color = sha256(name.encode()).hexdigest()[:6]
            if row["kind"] in ("Reel", "Video"):
                yield SimpleUploadedFile(name + ".mp4", sample_clip("0x" + color), "video/mp4")
                continue
            image = Image.new("RGB", (480, 300), "#" + color)
            draw = ImageDraw.Draw(image)
            draw.ellipse((300, 40, 380, 120), fill="#fff3cd")
            draw.polygon([(0, 210), (180, 100), (350, 200), (480, 145), (480, 300), (0, 300)], fill="#163f3d")
            draw.text((20, 260), f'Sample / {row["title"]} / {frame}', fill="white", font_size=18)
            data = BytesIO()
            image.save(data, "PNG")
            yield SimpleUploadedFile(name + ".png", data.getvalue(), "image/png")
