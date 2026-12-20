from django.core.management.base import BaseCommand
from media_assets.job_queue import check_next


class Command(BaseCommand):
    help = "Check one queued development dry run without sending media or generating output."

    def handle(self, **options):
        job = check_next()
        self.stdout.write(f"{job.pk} {job.status}" if job else "No queued dry runs.")
