from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    # Staff and superuser flags do not confer ownership of this application.
    is_owner = models.BooleanField(default=False, editable=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["is_owner"], condition=models.Q(is_owner=True), name="single_owner"
            )
        ]


class LoginWindow(models.Model):
    """One temporary failure counter per connection source, without storing the address."""

    source = models.CharField(max_length=64, primary_key=True)
    expires_at = models.DateTimeField(db_index=True)
    failures = models.PositiveSmallIntegerField(default=0)
