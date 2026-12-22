"""Opt-in A4 live check. No Django database, environment keys or persistent configuration."""
import getpass
import hashlib
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, Request, build_opener
from io import BytesIO
import logging
import os
import ssl
import re
import secrets
import sys
import tempfile
import time
from urllib.parse import parse_qs, urlsplit
import warnings

from botocore.exceptions import ClientError
from PIL import Image

from media_assets.storage import R2Store, StorageError

BUCKET = "pipeline-a4-private-test"


class CheckFailed(Exception):
    pass


def require(ok):
    if not ok:
        raise CheckFailed


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def request(endpoint, path):
    # Honor the Cloud network proxy and normal TLS checks without forwarding signed URLs.
    opener = build_opener(NoRedirect())
    req = Request(endpoint + path, headers={"Cache-Control": "no-cache"})
    try:
        response = opener.open(req, timeout=15)
    except HTTPError as error:
        response = error
    with response:
        return response.status, response.read(8192)


def check_read(label, endpoint, path, allowed, expected=None):
    status, body = request(endpoint, path)
    print(f"{label} returned HTTP {int(status)}.", flush=True)
    # R2 also rejects a missing authorization header with this specific XML error.
    if label == "Unsigned read" and status == 400:
        require(b"<Code>InvalidArgument</Code>" in body and
                b"<Message>Authorization</Message>" in body)
        return
    require(status in allowed)
    if expected is not None:
        require(body == expected)


def absent(store, key):
    try:
        store.client.head_object(Bucket=store.bucket, Key=key)
    except ClientError as exc:
        require(exc.response.get("ResponseMetadata", {}).get("HTTPStatusCode") == 404)
    else:
        raise CheckFailed


def verify(store, endpoint, progress=print):
    require(store.bucket == BUCKET)
    key = "media/" + secrets.token_hex(16)
    path = f"/{BUCKET}/{key}"
    output = BytesIO()
    Image.new("RGB", (64, 48), "teal").save(output, "PNG")
    data = output.getvalue()
    fingerprint = hashlib.sha256(data).digest()
    with tempfile.TemporaryFile() as backup:
        progress("Checking the dedicated test bucket is empty.", flush=True)
        listing = store.client.list_objects_v2(Bucket=BUCKET, MaxKeys=1)
        require(listing.get("KeyCount") == 0 and not listing.get("Contents"))
        progress("Uploading the generated PNG and checking its fingerprint.", flush=True)
        store.put(key, data, "image/png")
        owned = True
        try:
            retrieved = store.read(key)
            require(retrieved == data and hashlib.sha256(retrieved).digest() == fingerprint)
            backup.write(retrieved)
            progress("Original verified. Checking private and signed reads.", flush=True)
            signed = urlsplit(store.temporary_get(key))
            require(signed.scheme == "https" and signed.netloc == urlsplit(endpoint).netloc
                    and signed.path == path and not signed.fragment)
            params = parse_qs(signed.query)
            require(params.get("X-Amz-Expires") == ["300"])
            signature = params["X-Amz-Signature"][0]
            require(re.fullmatch("[0-9a-f]{64}", signature))
            target = path + "?" + signed.query
            altered = target.replace(signature, ("1" if signature[0] == "0" else "0") + signature[1:])
            require(altered != target)
            check_read("Unsigned read", endpoint, path, (401, 403))
            check_read("Signed read", endpoint, target, (200,), data)
            check_read("Altered signature", endpoint, altered, (403,))
            progress("Unsigned and altered reads denied. Signed read passed. Waiting 310 seconds.",
                  flush=True)
            time.sleep(310)
            check_read("Expired signature", endpoint, target, (403,))
            require(store.read(key) == data)
            progress("Expired read denied. Authenticated read passed. Checking recovery.", flush=True)
            store.remove(key)
            owned = False
            absent(store, key)
            backup.seek(0)
            store.put(key, backup.read(), "image/png")
            owned = True
            restored = store.read(key)
            require(restored == data and hashlib.sha256(restored).digest() == fingerprint)
            check_read("Unsigned read", endpoint, path, (401, 403))
            progress("Restored bytes and privacy verified.", flush=True)
        finally:
            if owned:
                store.remove(key)
                absent(store, key)
                progress("Temporary object removed and absence verified.", flush=True)


def verify_media(store, endpoint, progress=print):
    """Run after the empty-bucket privacy and expiry drill, on synthetic inputs only."""
    from media_assets.videos import sample_clip
    require(store.bucket == BUCKET)
    require(store.client.list_objects_v2(Bucket=BUCKET, MaxKeys=1).get("KeyCount") == 0)
    video = sample_clip()
    for role in ("reference", "source", "generated", "export"):
        image = BytesIO()
        Image.new("RGB", (128, 192), "green" if role == "reference" else "navy").save(image, "JPEG")
        for mime, data in [("image/jpeg", image.getvalue()), ("video/mp4", video)]:
            if role == "reference" and mime == "video/mp4":
                continue
            key = "media/" + secrets.token_hex(16)
            store.put(key, data, mime)
            try:
                require(store.read(key) == data)
                check_read("Unsigned read", endpoint, f"/{BUCKET}/{key}", (401, 403))
                if mime == "video/mp4":
                    response = store.client.get_object(Bucket=BUCKET, Key=key, Range="bytes=16-63")
                    with response["Body"] as stream:
                        require(stream.read(49) == data[16:64])
            finally:
                store.remove(key)
                absent(store, key)
        progress(f"{role} storage round trip passed.")


def use_system_trust():
    """Use the same trusted CA file as urllib in standalone validation processes."""
    cafile = ssl.get_default_verify_paths().cafile
    if cafile:
        os.environ.setdefault("AWS_CA_BUNDLE", cafile)


def main():
    use_system_trust()
    logging.disable(logging.CRITICAL)
    warnings.simplefilter("error", getpass.GetPassWarning)
    if not sys.stdin.isatty() or len(sys.argv) != 1:
        raise SystemExit("Use an interactive terminal without arguments.")
    print(f"Private A4 check for {BUCKET} only. All entries are hidden.", flush=True)
    try:
        account = getpass.getpass("Cloudflare account ID: ").strip()
        require(re.fullmatch("[0-9a-f]{32}", account))
        access = getpass.getpass("Test Access Key ID: ").strip()
        secret = getpass.getpass("Test Secret Access Key: ").strip()
        endpoint = f"https://{account}.r2.cloudflarestorage.com"
        store = R2Store.configured(endpoint, BUCKET, access, secret)
        require(getpass.getpass("Type RUN to start the approved test: ") == "RUN")
        verify(store, endpoint)
        verify_media(store, endpoint)
    except (Exception, KeyboardInterrupt) as exc:
        # Only report predefined categories. Never format raw SDK errors, keys or URLs.
        error = exc.__cause__ if isinstance(exc, StorageError) else exc
        if isinstance(error, ClientError):
            status = error.response.get("ResponseMetadata", {}).get("HTTPStatusCode")
            if type(status) is int:
                print(f"Storage service returned HTTP {status}.", flush=True)
        elif isinstance(error, OSError):
            print("Check the network connection and TLS settings.", flush=True)
        print("Incomplete. Check the last stage and bucket contents before retrying.", flush=True)
        return 1
    print("Live A4 object checks passed. Revoke the test token.", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
