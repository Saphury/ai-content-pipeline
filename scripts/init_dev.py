"""Create development-only secrets once, without displaying or overwriting them."""
import os
from pathlib import Path
import secrets

path = Path(__file__).resolve().parents[1] / ".env"
try:
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
except FileExistsError:
    print("Existing .env preserved.")
else:
    with os.fdopen(fd, "w") as env:
        for key in ("DJANGO_SECRET_KEY", "POSTGRES_PASSWORD"):
            env.write(f"{key}={secrets.token_urlsafe(48)}\n")
    print("Created private development settings.")
