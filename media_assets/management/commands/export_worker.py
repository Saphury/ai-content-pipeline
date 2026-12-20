import time
from django.core.management.base import BaseCommand, CommandError
from django.conf import settings
from media_assets.export_worker import run_next


class Command(BaseCommand):
    help = "Prepare private development exports with no external calls."

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true")

    def handle(self, **options):
        if settings.PRODUCTION:
            raise CommandError("Production processing is disabled.")
        while True:
            batch = run_next()
            if batch:
                self.stdout.write(f"{batch.pk} {batch.status}")
            if options["once"]:
                break
            if not batch:
                time.sleep(3)
