"""Seal an offline PostgreSQL custom dump and private media tree. No network."""
from getpass import getpass
from hashlib import file_digest
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory


def seal(dump, media, destination, password):
    if len(password) < 20 or any(c in password for c in "\r\n\0"):
        raise ValueError("Use a long single-line passphrase.")
    with dump.open("rb") as stream:
        if stream.read(5) != b"PGDMP":
            raise ValueError("Expected a custom PostgreSQL dump.")
    if not media.is_dir() or media.is_symlink() or dump.is_symlink():
        raise ValueError("Expected private media directory and regular dump.")
    files = {"database.dump": dump}
    for path in media.rglob("*"):
        if path.is_symlink() or not (path.is_file() or path.is_dir()):
            raise ValueError("Unsafe media entry.")
        if path.is_file():
            files["objects/" + path.relative_to(media).as_posix()] = path
    with TemporaryDirectory() as folder:
        root = Path(folder)
        manifest = {}
        for name, path in files.items():
            with path.open("rb") as stream:
                manifest[name] = file_digest(stream, "sha256").hexdigest()
        (root / "manifest.json").write_text(json.dumps(manifest))
        files["manifest.json"] = root / "manifest.json"
        with tarfile.open(root / "bundle", "w", dereference=True) as tar:
            for name, path in files.items():
                tar.add(path, arcname=name, recursive=False)
        def crypt(*args):
            subprocess.run(["gpg", "--homedir", folder, "--batch", "--pinentry-mode", "loopback",
                            "--no-symkey-cache", "--passphrase-fd", "0", *args],
                           input=(password+"\n").encode(), check=True)
        with destination.open("xb") as output:
            os.fchmod(output.fileno(), 0o600)
            subprocess.run(["gpg", "--homedir", folder, "--batch", "--pinentry-mode", "loopback",
                            "--no-symkey-cache", "--passphrase-fd", "0", "--cipher-algo", "AES256",
                            "--output", "-", "--symmetric", root / "bundle"],
                           input=(password+"\n").encode(), stdout=output, check=True)
        crypt("--output", root / "verified", "--decrypt", destination)
        with tarfile.open(root / "verified") as tar:
            if tar.getnames() != list(files) or json.load(tar.extractfile("manifest.json")) != manifest:
                raise ValueError("Inventory mismatch.")
            for name, expected in manifest.items():
                with tar.extractfile(name) as entry:
                    if file_digest(entry, "sha256").hexdigest() != expected:
                        raise ValueError("Backup mismatch.")
    print("Verified database and", len(manifest)-1, "media files after decryption.")


if __name__ == "__main__":
    if len(sys.argv) != 4 or not sys.stdin.isatty():
        sys.exit("Use a private terminal with arguments DUMP OBJECT_DIRECTORY OUTPUT.gpg")
    password = getpass("Backup passphrase: ")
    if password != getpass("Confirm passphrase: "):
        sys.exit("Mismatch.")
    seal(*map(Path, sys.argv[1:]), password)
