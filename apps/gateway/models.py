from django.core.validators import MinValueValidator
from django.db import models


class Plan(models.Model):
    """A set of limits a client app offers, such as Free or Pro."""

    client_app = models.ForeignKey(
        "client_apps.ClientApp", on_delete=models.CASCADE, related_name="plans"
    )
    name = models.CharField(max_length=80)
    requests_per_minute = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    # Empty means no monthly cap.
    monthly_quota = models.PositiveIntegerField(
        null=True, blank=True, validators=[MinValueValidator(1)]
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "plans"
        ordering = ["requests_per_minute"]
        constraints = [
            models.UniqueConstraint(fields=["client_app", "name"], name="unique_plan_name")
        ]

    def __str__(self):
        return f"{self.client_app} / {self.name}"


class RateLimit(models.Model):
    """An extra limit for one service, applied to each consumer separately."""

    service = models.OneToOneField(
        "client_apps.Service", on_delete=models.CASCADE, related_name="rate_limit"
    )
    requests_per_minute = models.PositiveIntegerField(validators=[MinValueValidator(1)])

    class Meta:
        db_table = "rate_limits"

    def __str__(self):
        return f"{self.service}: {self.requests_per_minute}/min"


class UsageCounter(models.Model):
    """How many requests were counted in one time window."""

    # Names what is counted, such as "consumer:5".
    key = models.CharField(max_length=100)
    window_start = models.DateTimeField()
    count = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "usage_counters"
        constraints = [
            models.UniqueConstraint(fields=["key", "window_start"], name="unique_counter")
        ]

    def __str__(self):
        return f"{self.key} {self.window_start:%Y-%m-%d %H:%M} = {self.count}"
