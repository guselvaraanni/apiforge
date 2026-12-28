from django.conf import settings
from django.db import models


class ApplicationAPIAccess(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"
        REVOKED = "revoked", "Revoked"

    application = models.ForeignKey(
        "applications.DeveloperApplication",
        on_delete=models.CASCADE,
        related_name="api_access_records",
    )
    registered_api = models.ForeignKey(
        "api_registry.RegisteredAPI",
        on_delete=models.CASCADE,
        related_name="application_access_records",
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    requested_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_api_access_records",
    )

    class Meta:
        db_table = "application_api_access"
        ordering = ["-requested_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["application", "registered_api"],
                name="unique_application_api_access",
            )
        ]
        indexes = [
            models.Index(fields=["application", "status"]),
            models.Index(fields=["registered_api", "status"]),
        ]

    def __str__(self):
        return f"{self.application_id}:{self.registered_api_id}:{self.status}"
