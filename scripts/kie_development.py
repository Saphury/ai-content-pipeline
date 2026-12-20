"""On-demand access for explicitly authorized local trials only."""
import os
from pathlib import Path
import re
import stat

from django.conf import settings


KEY_FILE = Path(settings.BASE_DIR).parent / ".pipeline-dev" / "kie"


def development_key():
    if settings.PRODUCTION or settings.DATABASES["default"]["HOST"] != "127.0.0.1":
        raise PermissionError("Development database required.")
    folder = KEY_FILE.parent.lstat()
    if (not stat.S_ISDIR(folder.st_mode) or folder.st_uid != os.getuid()
            or folder.st_mode & 0o077):
        raise PermissionError("Private development directory required.")
    with os.fdopen(os.open(KEY_FILE, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as source:
        info = os.fstat(source.fileno())
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                or info.st_mode & 0o077 or info.st_nlink != 1):
            raise PermissionError("Private key file required.")
        value = source.read(181)
    if not re.fullmatch(rb"[A-Za-z0-9_.-]{16,180}", value):
        raise ValueError("Invalid development key format.")
    return value.decode("ascii")
