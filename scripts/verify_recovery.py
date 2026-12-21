"""End-to-end PostgreSQL and private media drill. Only synthetic data and disposable databases."""

import hashlib
import json
import os
from io import BytesIO
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager

DOCKER = ["docker", "--host=unix:///var/run/docker.sock"]
ROLE = "pipeline_drill"
DB = "recovery_drill"


def docker(*args, **kwargs):
    return subprocess.check_output([*DOCKER, *args], **kwargs)


def wait_ready(container):
    for _ in range(60):
        probe = subprocess.run(
            [*DOCKER, "exec", container, "pg_isready", "-q", "-h", "127.0.0.1",
             "-U", ROLE, "-d", DB]
        )
        if not probe.returncode:
            return
        time.sleep(0.5)
    raise RuntimeError("Disposable PostgreSQL did not start")


@contextmanager
def database():
    # Docker chooses a free loopback port. No project volumes or .env are mounted.
    container = docker(
        "run", "--rm", "-d", "-p", "127.0.0.1::5432",
        "-e", "POSTGRES_PASSWORD", "-e", f"POSTGRES_USER={ROLE}",
        "-e", f"POSTGRES_DB={DB}", "postgres:17-bookworm",
    ).decode().strip()
    try:
        wait_ready(container)
        yield container
    finally:
        docker("stop", container)


def check(container, stage):
    # Each run starts a new Django process, with a fresh connection.
    address = docker("port", container, "5432/tcp").decode().strip()
    host, port = address.rsplit(":", 1)
    if host != "127.0.0.1" or not port.isdigit() or port == "55432":
        raise RuntimeError("Refusing an unexpected database address")
    return subprocess.check_output(
        [sys.executable, "-m", "scripts.verify_recovery", stage, port]
    ).strip()


def exercise(stage, port):
    import django
    from config import settings

    os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"
    settings.DATABASES["default"].update(NAME=DB, USER=ROLE, PORT=port)
    settings.PRIVATE_MEDIA_ROOT = Path(os.environ["DRILL_STORAGE"])
    django.setup()

    from django.contrib.sessions.models import Session
    from django.core.management import call_command
    from django.core.files.uploadedfile import SimpleUploadedFile
    from PIL import Image
    from django.db import connection
    from django.test import Client

    from accounts.models import User
    from audit.models import AuditEvent
    from media_assets.models import FileRecord

    def require(condition, message):
        if not condition:
            raise RuntimeError(message)

    require(connection.settings_dict["NAME"] == DB and port != "55432", "Unsafe target")
    password = os.environ["DRILL_OWNER_PASSWORD"]
    if stage == "seed":
        # Create the A2 account before applying the new tables.
        for app in ("accounts", "sessions"):
            call_command("migrate", app, interactive=False, verbosity=0)
        User.objects.create_user("owner", password=password, is_owner=True)
        call_command("migrate", interactive=False, verbosity=0)
        call_command("migrate", interactive=False, verbosity=0)
    call_command("migrate", check_unapplied=True, interactive=False, verbosity=0)

    owner = User.objects.get(is_owner=True)
    require(owner.is_active and owner.check_password(password), "Owner credentials changed")
    require(Session.objects.exists() == (stage == "restart"), "Unexpected session state")
    client = Client(HTTP_HOST="127.0.0.1")
    require(client.get("/").status_code == 302, "Signed-out access was allowed")
    require(client.login(username="owner", password=password), "Could not authenticate")
    data = BytesIO()
    Image.new("RGB", (64, 48), "teal").save(data, "PNG")
    if stage == "seed":
        fixture = SimpleUploadedFile("sample.png", data.getvalue(), "image/png")
        require(client.post("/media/upload/", {"image": fixture}).status_code == 302,
                "Private upload failed")
        require(client.post("/check/save/").status_code == 302, "Save failed")
    from profiles.models import ReferenceVersion

    reference_ids = []
    for previous, color in enumerate(("blue", "orange")):
        sample = BytesIO()
        Image.new("RGB", (64, 48), color).save(sample, "PNG")
        if stage == "seed":
            upload = SimpleUploadedFile("pose.png", sample.getvalue(), "image/png")
            result = client.post("/models/1/references/", {
                "pose": "face", "previous": previous, "image": upload,
            })
            require(result.status_code == 302, "Master upload failed")
        ref = ReferenceVersion.objects.get(profile_id=1, pose="face", version=previous + 1)
        path = f"/models/1/references/{ref.original_id.hex}/download/"
        require(client.get(path.replace("/1/", "/3/")).status_code == 404, "Cross-profile read")
        require(Client(HTTP_HOST="127.0.0.1").get(path).status_code == 302, "Anonymous master read")
        download = client.get(path)
        require(b"".join(download.streaming_content) == sample.getvalue(), "Master mismatch")
        reference_ids.extend([ref.pk, ref.original_id, ref.original.sha256,
                              ref.original.events.get(action="uploaded", actor=owner).pk])
    from profiles.models import Profile

    if stage == "seed":
        sample = BytesIO()
        Image.new("RGB", (64, 48), "purple").save(sample, "PNG")
        result = client.post("/models/1/references/", dict(
            pose="new", label="Back", previous=0,
            image=SimpleUploadedFile("back.png", sample.getvalue(), "image/png")))
        require(result.status_code == 302, "Extra master failed")
        payload = dict(action="mapping", zernio_profile="demo", account="demo_ig")
        require(client.post("/models/1/settings/", payload).status_code == 302, "Settings save failed")
    profile = Profile.objects.get(pk=1)
    require(profile.settings_events.count() == 1, "Settings history lost")
    from media_assets.models import SpendEntry
    from media_assets.spending import reserve_search, reconcile
    from django.test import override_settings
    if stage == "seed":
        from uuid import uuid4
        profile.reference_profiles.create(platform="instagram", username="fixture")
        with override_settings(DAILY_SPEND_USD="1", MONTHLY_SPEND_USD="2"):
            settled = reserve_search(uuid4(), "instagram", 50)
            reconcile(settled.pk, "succeeded", "0.01")
            pending = reserve_search(uuid4(), "tiktok", 50)
            reconcile(pending.pk, "unknown")
    reference_ids.append(profile.reference_profiles.get(platform="instagram").url)
    require(SpendEntry.objects.filter(result="unknown", actual=None).count() == 1,
            "Unconfirmed submission lost")
    require(SpendEntry.objects.filter(result="succeeded", actual="0.01").count() == 1,
            "Settled cost lost")
    reference_ids.extend(SpendEntry.objects.order_by("job").values_list(
        "job", "endpoint", "reserved", "actual", "result", "created_at", "reconciled_at"))
    extra = profile.references.get(pose="extra:Back")
    response = client.get(f"/models/1/references/{extra.original_id.hex}/download/")
    require(response.status_code == 200, "Extra master unavailable")
    reference_ids.extend([extra.original_id, hashlib.sha256(b"".join(response.streaming_content)).hexdigest()])
    reference_ids.extend([profile.instagramdraft.account, profile.instagramdraft.zernio_profile,
                          list(profile.settings_events.order_by("pk").values_list("actor_id", "action"))])
    from media_assets.models import Source
    source_bytes = BytesIO()
    Image.new("RGB", (64, 48), "navy").save(source_bytes, "PNG")
    if stage == "seed":
        result = client.post("/sources/", dict(profile=3, route="review", platform="manual",
            url="https://example.org/fixture",
            image=SimpleUploadedFile("source.png", source_bytes.getvalue(), "image/png")))
        require(result.status_code == 302, "Source import failed")
    source = Source.objects.get(profile_id=3, url="https://example.org/fixture", route="review")
    response = client.get(f"/sources/{source.original_id}/download/")
    require(response.status_code == 200 and b"".join(response.streaming_content) == source_bytes.getvalue(),
            "Source original changed")
    reference_ids.extend([source.pk, source.original_id,
                          source.original.events.get(action="uploaded", actor=owner).pk])
    if stage == "seed":
        from media_assets.videos import sample_clip
        result = client.post("/sources/", dict(profile=1, route="generate", platform="manual",
            image=SimpleUploadedFile("clip.mp4", sample_clip(), "video/mp4")))
        require(result.status_code == 302, "Video import failed")
    clip = Source.objects.get(profile_id=1, original__duration_ms=4000, route="generate")
    response = client.get(f"/sources/{clip.original_id}/download/")
    require(response.status_code == 200, "Video unavailable")
    reference_ids.extend([clip.pk, clip.original_id, hashlib.sha256(b"".join(response.streaming_content)).hexdigest(),
                          clip.original.events.get(action="uploaded", actor=owner).pk])
    if stage == "seed":
        slides = []
        for color in ("red", "green", "yellow"):
            output = BytesIO()
            Image.new("RGB", (42, 42), color).save(output, "PNG")
            slides.append(SimpleUploadedFile(color+".png", output.getvalue(), "image/png"))
        result = client.post("/sources/", dict(profile=1, route="review", platform="manual",
            image=slides, mode="carousel"))
        require(result.status_code == 302, "Carousel import failed")
    cover = Source.objects.get(original__filename="red.png", position=1)
    if stage == "seed":
        from uuid import uuid4
        model = Profile.objects.get(pk=3)
        cover.uses.create(actor=owner, profile=model, model_name=model.name,
                          phase="generate", sequence=1, workflow_id=uuid4())
    ordered = [cover, *cover.slides.order_by("position")]
    require([s.original.filename for s in ordered] == ["red.png", "green.png", "yellow.png"],
            "Carousel order changed")
    for slide in ordered:
        response = client.get(f"/sources/{slide.original_id}/download/")
        require(response.status_code == 200, "Missing slide")
        reference_ids.extend([slide.pk, slide.position, slide.cover_id, slide.original_id,
                              hashlib.sha256(b"".join(response.streaming_content)).hexdigest()])
    from django.test.utils import setup_test_environment
    from media_assets.models import MediaExport
    from media_assets.export_worker import run_next
    setup_test_environment()
    order = [item.pk for item in reversed(ordered)]
    if stage == "seed":
        roots = client.get("/review/").context["direct"]
        token = next(row.ticket for row in roots if row.pk == cover.pk)
        response = client.post("/review/", dict(direct=token, decision="approved", order=order))
        require(response.status_code == 302, "Carousel approval failed")
        prepare = f"/library/direct/{cover.decisions.get().pk}/"
        ticket = client.get(prepare).context["ticket"]
        response = client.post(prepare, dict(ticket=ticket, ratio="original", framing="fit"))
        require(response.status_code == 302 and run_next().status == "ready", "Export failed")
    require(cover.uses.count() == 2 and b"Previously used" in client.get("/sources/").content,
            "Usage history missing")
    reference_ids.extend(list(cover.uses.values_list("pk", "sequence", "actor_id", "profile_id",
                                                   "model_name", "phase", "recorded_at", "workflow_id")))
    decision = cover.decisions.get(actor=owner, decision="approved")
    require([row[0] for row in decision.manifest] == order, "Approval order lost")
    batch = MediaExport.objects.get(owner=owner, direct=decision, status="ready")
    require(len(batch.files) == 3, "Incomplete export or missing use")
    reference_ids.extend([decision.pk, decision.manifest, batch.pk, batch.fingerprint, batch.files])
    for index, slide in enumerate(reversed(ordered), 1):
        path = f"/exports/{batch.pk}/{index}/"
        require(Client(HTTP_HOST="127.0.0.1").get(path).status_code == 302, "Anonymous export")
        response = client.get(path)
        require(response.status_code == 200 and hashlib.sha256(response.content).hexdigest() ==
                slide.original.sha256, "Ordered lossless derivative changed")
    asset = FileRecord.objects.get(state="ready", reference__isnull=True, source__isnull=True)
    creation = asset.events.get(action="uploaded", actor=owner)
    require(asset.owner_id == owner.pk, "Media ownership changed")
    path = f"/media/{asset.id}/download/"
    require(Client(HTTP_HOST="127.0.0.1").get(path).status_code == 302, "Anonymous file access")
    response = client.get(path)
    require(response.status_code == 200 and b"".join(response.streaming_content) == data.getvalue(),
            "Private original missing or damaged")
    downloads = asset.events.filter(action="downloaded", actor=owner).count()
    require(downloads == {"seed": 1, "restart": 2, "restore": 3}[stage], "Download history lost")
    record = FileRecord.objects.get(state="check")
    event = AuditEvent.objects.get(file_record=record)
    require(record.owner_id == event.actor_id == owner.pk and event.file_record_id == record.pk,
            "Owner or audit link changed")
    require(str(record.pk).encode() in client.get("/").content, "Dashboard record missing")
    snapshot = [owner.pk, owner.username, record.pk, record.created_at, record.filename,
                record.object_key, record.content_type, record.size_bytes, record.sha256,
                record.state, event.pk, event.action, event.occurred_at]
    snapshot.extend(reference_ids)
    snapshot.extend([asset.pk, asset.object_key, asset.created_at, asset.sha256,
                     asset.width, asset.height, asset.size_bytes, asset.filename,
                     asset.content_type, creation.pk, creation.occurred_at])
    print(hashlib.sha256(json.dumps(snapshot, default=str).encode()).hexdigest())


def main():
    os.environ.update(POSTGRES_PASSWORD=secrets.token_urlsafe(36),
                      DJANGO_SECRET_KEY=secrets.token_urlsafe(48),
                      DRILL_OWNER_PASSWORD=secrets.token_urlsafe(30))
    with tempfile.TemporaryFile() as archive, tempfile.TemporaryDirectory() as copies:
        backup = Path(copies) / "backup"
        with database() as source, tempfile.TemporaryDirectory() as storage:
            os.environ["DRILL_STORAGE"] = storage
            original = check(source, "seed")
            docker("restart", source)
            wait_ready(source)
            if check(source, "restart") != original:
                raise RuntimeError("Restart changed persistent data")
            print("Restart passed. Owner, original image, records and events match.")
            shutil.copytree(storage, backup)
            subprocess.run(
                [*DOCKER, "exec", source, "pg_dump", "-U", ROLE, "-d", DB, "-Fc",
                 "--exclude-table-data=public.accounts_loginwindow", "--exclude-table-data=public.django_session"], stdout=archive, check=True,
            )
        # The source database and source media directory have both been removed.
        from scripts.seal_backup import seal
        dump = Path(copies) / "database.dump"
        archive.seek(0)
        with dump.open("xb") as stream:
            shutil.copyfileobj(archive, stream)
        seal(dump, backup, Path(copies) / "backup.gpg", secrets.token_urlsafe(40))
        restored = Path(copies) / "restored"
        shutil.copytree(backup, restored)
        os.environ["DRILL_STORAGE"] = str(restored)
        archive.seek(0)
        with database() as target:
            docker("exec", "-i", target, "pg_restore", "-U", ROLE, "-d", DB,
                   "--no-owner", "--no-privileges", "--exit-on-error", "--single-transaction",
                   stdin=archive)
            if check(target, "restore") != original:
                raise RuntimeError("Restored data differs")
            print("Restore passed. Original bytes and history match. Sign-in required. No sessions restored.")


if __name__ == "__main__":
    if len(sys.argv) == 1:
        main()
    else:
        exercise(*sys.argv[1:])
