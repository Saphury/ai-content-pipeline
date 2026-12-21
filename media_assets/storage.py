"""Private object stores. Keys come from the server, never from upload names."""
import os
import re
from contextlib import closing
from functools import wraps
from pathlib import Path
from tempfile import NamedTemporaryFile

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

MAX_BYTES = 5 * 1024 * 1024
MAX_REFERENCE_BYTES = 10 * 1024 * 1024
MAX_VIDEO_BYTES = 25 * 1024 * 1024


class StorageError(Exception):
    """Safe to catch without exposing private paths or provider diagnostics."""


class KeyOccupied(StorageError):
    """A pre-existing object is never ours to delete."""


def operation(method):
    @wraps(method)
    def checked(self, key, *args):
        if not re.fullmatch(r"media/[0-9a-f]{32}", key):
            raise StorageError
        try:
            return method(self, key, *args)
        except FileExistsError as exc:
            raise KeyOccupied from exc
        except ClientError as exc:
            if exc.response.get("Error", {}).get("Code") in {"PreconditionFailed", "412"}:
                raise KeyOccupied from exc
            raise StorageError from exc
        except (OSError, BotoCoreError) as exc:
            raise StorageError from exc
    return checked


class LocalStore:
    def __init__(self, root):
        self.root = Path(root)

    @operation
    def put(self, key, data, content_type):
        path = self.root / key
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        # Publish only complete bytes. A collision must never replace a prior object.
        with NamedTemporaryFile(dir=path.parent, prefix=".writing-") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
            os.link(stream.name, path)

    @operation
    def read(self, key):
        with open(self.root / key, "rb", opener=lambda p, flags: os.open(
                p, flags | os.O_NOFOLLOW)) as stream:
            return stream.read(MAX_VIDEO_BYTES + 1)

    @operation
    def remove(self, key):
        (self.root / key).unlink(missing_ok=True)


class R2Store:
    def __init__(self, client, bucket):
        self.client = client
        self.bucket = bucket

    @classmethod
    def configured(cls, endpoint, bucket, access_key, secret):
        # Explicit credentials only. Never fall back to machine credentials.
        if not (re.fullmatch(r"https://[a-f0-9]{32}\.r2\.cloudflarestorage\.com", endpoint)
                and re.fullmatch(r"[a-z0-9][a-z0-9-]{1,61}[a-z0-9]", bucket)
                and access_key and secret):
            raise ImproperlyConfigured("Private R2 configuration is incomplete.")
        client = boto3.client(
            "s3", endpoint_url=endpoint, aws_access_key_id=access_key,
            aws_secret_access_key=secret, region_name="auto",
            config=Config(signature_version="s3v4", s3={"addressing_style": "path"},
                          connect_timeout=3, read_timeout=10, retries={"total_max_attempts": 1},
                          request_checksum_calculation="when_required",
                          response_checksum_validation="when_required"),
        )
        return cls(client, bucket)

    @operation
    def put(self, key, data, content_type):
        self.client.put_object(Bucket=self.bucket, Key=key, Body=data, ContentType=content_type,
                               CacheControl="private, no-store", IfNoneMatch="*")

    @operation
    def read(self, key):
        with closing(self.client.get_object(Bucket=self.bucket, Key=key)["Body"]) as body:
            return body.read(MAX_VIDEO_BYTES + 1)

    @operation
    def remove(self, key):
        self.client.delete_object(Bucket=self.bucket, Key=key)

    @operation
    def temporary_get(self, key):
        return self.client.generate_presigned_url(
            "get_object", Params={"Bucket": self.bucket, "Key": key},
            ExpiresIn=300, HttpMethod="GET",
        )


def private_store():
    if settings.PRODUCTION:
        return R2Store.configured(*settings.PRIVATE_R2)
    return LocalStore(settings.PRIVATE_MEDIA_ROOT)
