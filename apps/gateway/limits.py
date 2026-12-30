"""Count requests and stop callers who go over their limit."""

import math
from datetime import timedelta

from django.db.models import F
from django.utils import timezone

from apps.gateway.exceptions import GatewayError
from apps.gateway.models import UsageCounter

# Used for consumers that have no plan.
DEFAULT_PER_MINUTE = 60


def count_request(key, window_start, limit):
    """Add one to the counter. Return the new count, or None if over the limit."""
    counter, _ = UsageCounter.objects.get_or_create(key=key, window_start=window_start)
    # One UPDATE checks and adds together, so parallel requests can't slip past.
    updated = UsageCounter.objects.filter(pk=counter.pk, count__lt=limit).update(
        count=F("count") + 1
    )
    if not updated:
        return None
    counter.refresh_from_db(fields=["count"])
    return counter.count


def check_limits(consumer):
    """Count this request and return rate limit headers."""
    limit = consumer.plan.requests_per_minute if consumer.plan else DEFAULT_PER_MINUTE

    now = timezone.now()
    window_start = now.replace(second=0, microsecond=0)
    count = count_request(f"consumer:{consumer.id}", window_start, limit)

    if count is None:
        reset_at = window_start + timedelta(minutes=1)
        retry_after = max(math.ceil((reset_at - now).total_seconds()), 1)
        raise GatewayError(
            "Too many requests. Try again shortly.",
            "rate_limit_exceeded",
            429,
            headers={
                "Retry-After": str(retry_after),
                "X-RateLimit-Limit": str(limit),
                "X-RateLimit-Remaining": "0",
            },
        )

    return {
        "X-RateLimit-Limit": str(limit),
        "X-RateLimit-Remaining": str(max(limit - count, 0)),
    }
