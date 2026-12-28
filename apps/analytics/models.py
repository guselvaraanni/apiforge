from django.db import models


class APIUsageLog(models.Model):
    application = models.ForeignKey(
        "applications.DeveloperApplication",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="usage_logs",
    )
    registered_api = models.ForeignKey(
        "api_registry.RegisteredAPI",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="usage_logs",
    )
    api_key = models.ForeignKey(
        "api_keys.APIKey",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="usage_logs",
    )
    http_method = models.CharField(max_length=10)
    request_path = models.CharField(max_length=255)
    status_code = models.PositiveSmallIntegerField()
    duration_ms = models.PositiveIntegerField()
    success = models.BooleanField(db_index=True)
    error_code = models.CharField(max_length=64, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = "api_usage_logs"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["application", "created_at"]),
            models.Index(fields=["registered_api", "created_at"]),
        ]

    def __str__(self):
        return f"{self.http_method} {self.request_path} {self.status_code}"
