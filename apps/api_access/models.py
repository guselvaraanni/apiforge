from django.db import models


class ServiceAccess(models.Model):
    """Allows one consumer to use one service."""

    consumer = models.ForeignKey(
        "applications.Consumer", on_delete=models.CASCADE, related_name="access"
    )
    service = models.ForeignKey(
        "client_apps.Service", on_delete=models.CASCADE, related_name="access"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "service_access"
        verbose_name_plural = "service access"
        constraints = [
            models.UniqueConstraint(
                fields=["consumer", "service"], name="unique_service_access"
            )
        ]

    def __str__(self):
        return f"{self.consumer} -> {self.service}"
