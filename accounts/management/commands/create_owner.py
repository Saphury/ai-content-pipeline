import sys
from getpass import getpass

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import IntegrityError, transaction

from accounts.models import User


class Command(BaseCommand):
    help = "Privately initialize the single owner account in a terminal."
    requires_migrations_checks = True

    def handle(self, *args, **options):
        if User.objects.filter(is_owner=True).exists():
            raise CommandError("An owner already exists. No account was changed.")
        if not sys.stdin.isatty():
            raise CommandError("Use a private interactive terminal.")
        owner = User(username="owner", is_owner=True)
        self.stdout.write("AI Content Pipeline  /  Owner setup\n")
        self.stdout.write("Username   owner")
        self.stdout.write("Choose a unique development password of at least 12 characters.")
        self.stdout.write("Typing stays hidden. Press Enter after each entry.\n")
        while True:
            password = getpass("New password: ")
            try:
                validate_password(password, owner)
            except ValidationError as exc:
                self.stderr.write(" ".join(exc.messages))
                continue
            if password == getpass("Confirm password: "):
                break
            self.stderr.write("Passwords do not match. Try again.")
        owner.set_password(password)
        try:
            with transaction.atomic():
                owner.save(force_insert=True)
        except IntegrityError as exc:
            raise CommandError("Owner or username already exists. Nothing was replaced.") from exc
        self.stdout.write(self.style.SUCCESS("Owner created. Sign in as owner in the browser."))
