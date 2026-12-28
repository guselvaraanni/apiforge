from django.conf import settings
from django.db import models


class RateLimitConfiguration(models.Model):
    application = models.OneToOneField(
        "applications.DeveloperApplication",
        on_delete=models.CASCADE,
        related_name="rate_limit",
    )
    requests_per_minute = models.PositiveIntegerField(default=100)
    requests_per_hour = models.PositiveIntegerField(default=1000)
    is_enabled = models.BooleanField(default=True)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="updated_rate_limits",
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "rate_limit_configurations"

    def __str__(self):
        return f"Rate limit for application {self.application_id}"


class APIRequestCounter(models.Model):
    class WindowType(models.TextChoices):
        MINUTE = "minute", "Minute"
        HOUR = "hour", "Hour"

    application = models.ForeignKey(
        "applications.DeveloperApplication",
        on_delete=models.CASCADE,
        related_name="request_counters",
    )
    window_type = models.CharField(max_length=10, choices=WindowType.choices)
    window_start = models.DateTimeField()
    request_count = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "api_request_counters"
        constraints = [
            models.UniqueConstraint(
                fields=["application", "window_type", "window_start"],
                name="unique_application_rate_limit_window",
            )
        ]
        indexes = [
            models.Index(fields=["application", "window_type", "window_start"]),
        ]

    def __str__(self):
        return (
            f"{self.application_id}:{self.window_type}:"
            f"{self.window_start.isoformat()}:{self.request_count}"
        )
