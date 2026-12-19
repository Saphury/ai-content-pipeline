"""Stage development metadata only, using GET requests against existing paid runs."""
import json
import os
from pathlib import Path
import re

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
import django
django.setup()

from django.conf import settings
from media_assets.apify_probe import api, SpendEntry
from media_assets.direct import LinkForm, assets


def stage(token):
    catalog = {}
    for entry in SpendEntry.objects.filter(result="succeeded", actual__isnull=False).order_by("created_at"):
        if entry.endpoint not in ("apify/instagram-scraper", "clockworks/tiktok-scraper"):
            continue
        run = api(token, "actor-runs/" + entry.provider_run)["data"]
        store, dataset = run["defaultKeyValueStoreId"], run["defaultDatasetId"]
        if run["id"] != entry.provider_run or not all(re.fullmatch("[a-zA-Z0-9]{1,64}", x) for x in (store, dataset)):
            raise ValueError
        inputs = api(token, f"key-value-stores/{store}/records/INPUT")
        urls = inputs.get("directUrls") or inputs.get("postURLs") or []
        if len(urls) != 1:
            continue
        form = LinkForm({"url": urls[0]})
        if not form.is_valid():
            continue
        url = form.cleaned_data["url"]
        rows = api(token, f"datasets/{dataset}/items?limit=2&clean=true")
        if len(rows) != 1:
            continue
        row = rows[0]
        try:
            assets(url, row, store)
        except (ValueError, KeyError, TypeError):
            continue
        fields = ("type", "shortCode", "displayUrl", "videoUrl", "id", "webVideoUrl", "mediaUrls", "isSlideshow")
        def minimal(part):
            return {k: part[k] for k in fields if k in part}
        safe = minimal(row)
        if url.startswith("https://www.tiktok.com/"):
            safe["videoMeta"] = {"coverUrl": (row.get("videoMeta") or {}).get("coverUrl")}
            if row.get("isSlideshow"):
                safe["slideshowImageLinks"] = [{"tiktokLink": x["tiktokLink"]} for x in row["slideshowImageLinks"]]
        safe["childPosts"] = [minimal(part) for part in row.get("childPosts", [])]
        catalog[url] = dict(row=safe, store=store, job=str(entry.job))
    return catalog


if __name__ == "__main__":
    if settings.PRODUCTION:
        raise SystemExit("Development only")
    try:
        catalog = stage(Path(os.environ["C5_TOKEN_FILE"]).read_text().strip())
        with os.fdopen(os.open(os.environ["C5_RESULT_FILE"], os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "w") as out:
            json.dump(catalog, out)
        print("Staged posts", len(catalog))
    except Exception as exc:
        raise SystemExit("Staging failed: " + type(exc).__name__) from None
