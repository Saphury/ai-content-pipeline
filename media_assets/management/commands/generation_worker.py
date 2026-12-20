import time
from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from media_assets.dispatch import advance, enabled
from media_assets.models import GenerationJob


class Command(BaseCommand):
    help = "Process reviewed development jobs. Never resubmit uncertain tasks."

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true")
        parser.add_argument("--job")

    def handle(self, **opts):
        if not enabled():
            raise CommandError("Development generation disabled.")
        with connection.cursor() as cursor:
            cursor.execute("SELECT pg_try_advisory_lock(51750402)")
            if not cursor.fetchone()[0]:
                raise CommandError("Generation worker already running.")
            try:
                while True:
                    jobs = GenerationJob.objects.filter(dry_run=False,
                        status__in=["queued", "running", "retry_read"]).order_by("created_at")
                    if opts["job"]:
                        jobs = jobs.filter(pk=opts["job"])
                    for job in jobs:
                        self.stdout.write(f"{job.pk} {advance(job)}")
                    if opts["once"]:
                        break
                    time.sleep(10)
            finally:
                cursor.execute("SELECT pg_advisory_unlock(51750402)")
