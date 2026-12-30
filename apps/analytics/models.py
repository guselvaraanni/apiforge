import uuid

from django.db import models


class RequestLog(models.Model):
    """One request handled by the gateway."""

    request_id = models.UUIDField(default=uuid.uuid4, unique=True)
    # Logs outlive the records they point to.
    client_app = models.ForeignKey(
        "client_apps.ClientApp", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="request_logs",
    )
    consumer = models.ForeignKey(
        "applications.Consumer", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="request_logs",
    )
    endpoint = models.ForeignKey(
        "client_apps.Endpoint", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="request_logs",
    )
    api_key = models.ForeignKey(
        "api_keys.APIKey", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="request_logs",
    )
    # Sent by the consumer in X-End-User, so it is unverified.
    end_user = models.CharField(max_length=150, blank=True)
    method = models.CharField(max_length=10)
    path = models.CharField(max_length=255)
    status = models.PositiveSmallIntegerField()
    duration_ms = models.PositiveIntegerField()
    error_code = models.CharField(max_length=64, blank=True)
    response_preview = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = "request_logs"
        ordering = ["-created_at", "-id"]
        indexes = [models.Index(fields=["client_app", "created_at"])]

    def __str__(self):
        return f"{self.method} {self.path} {self.status}"


class ProcessStep(models.Model):
    """One thing the gateway did while handling a request."""

    class Result(models.TextChoices):
        PASSED = "passed", "Passed"
        FAILED = "failed", "Failed"

    request_log = models.ForeignKey(
        RequestLog, on_delete=models.CASCADE, related_name="steps"
    )
    step = models.CharField(max_length=50)
    result = models.CharField(max_length=10, choices=Result.choices)
    detail = models.CharField(max_length=255, blank=True)

    class Meta:
        db_table = "process_steps"
        ordering = ["id"]

    def __str__(self):
        return f"{self.step}: {self.result}"
