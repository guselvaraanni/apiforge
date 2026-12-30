"""Count requests and stop callers who go over their limit."""

import math
from datetime import timedelta

from django.db import transaction
from django.db.models import F
from django.utils import timezone

from apps.client_apps.services import path_prefix
from apps.gateway.exceptions import GatewayError
from apps.gateway.models import RateLimit, UsageCounter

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


def limit_headers(limit, remaining):
    return {"X-RateLimit-Limit": str(limit), "X-RateLimit-Remaining": str(remaining)}


# Raising an error undoes every count, so rejected requests use nothing.
@transaction.atomic
def check_limits(consumer, path):
    """Count this request and return rate limit headers."""
    now = timezone.now()
    window_start = now.replace(second=0, microsecond=0)

    plan_limit = consumer.plan.requests_per_minute if consumer.plan else DEFAULT_PER_MINUTE
    limits = [(f"consumer:{consumer.id}", plan_limit, "Too many requests.")]

    service_limit = RateLimit.objects.filter(
        service__client_app_id=consumer.client_app_id,
        service__prefix=path_prefix(path),
    ).first()
    if service_limit:
        limits.append(
            (
                f"consumer:{consumer.id}:service:{service_limit.service_id}",
                service_limit.requests_per_minute,
                "Too many requests for this service.",
            )
        )

    tightest = None
    for key, limit, message in limits:
        count = count_request(key, window_start, limit)
        if count is None:
            reset_at = window_start + timedelta(minutes=1)
            retry_after = max(math.ceil((reset_at - now).total_seconds()), 1)
            headers = {**limit_headers(limit, 0), "Retry-After": str(retry_after)}
            raise GatewayError(
                f"{message} Try again shortly.", "rate_limit_exceeded", 429, headers
            )

        # Report the limit the caller is closest to reaching.
        remaining = max(limit - count, 0)
        if tightest is None or remaining < tightest[1]:
            tightest = (limit, remaining)

    return limit_headers(*tightest)
