from django.db import models


class Consumer(models.Model):
    """A customer of a client app who calls its APIs."""

    client_app = models.ForeignKey(
        "client_apps.ClientApp", on_delete=models.CASCADE, related_name="consumers"
    )
    name = models.CharField(max_length=120)
    email = models.EmailField()
    # The plan field is added in Phase 6, together with plans.
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "consumers"
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["client_app", "email"], name="unique_consumer_email"
            )
        ]

    def __str__(self):
        return self.name
