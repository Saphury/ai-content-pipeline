from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError

from media_assets.storage import StorageError
from media_assets.uploads import cleanup_pending


class Command(BaseCommand):
    help = "Remove interrupted private writes older than one hour."

    def handle(self, *args, **options):
        try:
            cleanup_pending()
        except (DatabaseError, StorageError):
            raise CommandError("Cleanup incomplete. Check storage and database, then rerun.") from None
        self.stdout.write("Interrupted upload check complete.")
