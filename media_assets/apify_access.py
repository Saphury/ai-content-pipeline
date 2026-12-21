"""Server-only sourcing switch. Development files never supply production credentials."""
import os
from pathlib import Path

from django.conf import settings


def disabled():
    return settings.PRODUCTION and not (settings.SOFT_LAUNCH and settings.APIFY_ENABLED)


def credential():
    if settings.PRODUCTION:
        return "" if disabled() else settings.APIFY_API_TOKEN
    path = os.environ.get("C5_TOKEN_FILE")
    return Path(path).read_text().strip() if path else ""
