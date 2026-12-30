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
    """Add one to the counter. Return the new count, or None if over the limit.

    A limit of None just counts.
    """
    counter, _ = UsageCounter.objects.get_or_create(key=key, window_start=window_start)
    rows = UsageCounter.objects.filter(pk=counter.pk)
    if limit is not None:
        rows = rows.filter(count__lt=limit)
    # One UPDATE checks and adds together, so parallel requests can't slip past.
    updated = rows.update(count=F("count") + 1)
    if not updated:
        return None
    counter.refresh_from_db(fields=["count"])
    return counter.count


def limit_headers(limit, remaining):
    return {"X-RateLimit-Limit": str(limit), "X-RateLimit-Remaining": str(remaining)}


def retry_after(now, reset_at):
    return str(max(math.ceil((reset_at - now).total_seconds()), 1))


def per_minute_limit(consumer):
    return consumer.plan.requests_per_minute if consumer.plan else DEFAULT_PER_MINUTE


def month_start(now):
    return now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)


def check_quota(consumer, now):
    """Count this request against the calendar month (UTC)."""
    start = month_start(now)
    quota = consumer.plan.monthly_quota if consumer.plan else None
    # Usage is counted even without a quota, so it can still be shown.
    count = count_request(f"consumer:{consumer.id}:month", start, quota)

    if count is None:
        next_month = month_start(start + timedelta(days=32))
        raise GatewayError(
            "Monthly quota used up.",
            "quota_exceeded",
            429,
            headers={
                "X-Quota-Limit": str(quota),
                "X-Quota-Remaining": "0",
                "Retry-After": retry_after(now, next_month),
            },
        )
    if quota is None:
        return {}
    return {"X-Quota-Limit": str(quota), "X-Quota-Remaining": str(max(quota - count, 0))}


# Raising an error undoes every count, so rejected requests use nothing.
@transaction.atomic
def check_limits(consumer, path):
    """Count this request and return rate limit and quota headers."""
    now = timezone.now()
    window_start = now.replace(second=0, microsecond=0)
    # Checked first, because waiting a minute won't help once the quota is gone.
    quota_headers = check_quota(consumer, now)

    limits = [
        (f"consumer:{consumer.id}", per_minute_limit(consumer), "Too many requests.")
    ]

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
            headers = limit_headers(limit, 0)
            headers["Retry-After"] = retry_after(now, window_start + timedelta(minutes=1))
            raise GatewayError(
                f"{message} Try again shortly.", "rate_limit_exceeded", 429, headers
            )

        # Report the limit the caller is closest to reaching.
        remaining = max(limit - count, 0)
        if tightest is None or remaining < tightest[1]:
            tightest = (limit, remaining)

    return {**limit_headers(*tightest), **quota_headers}


def usage_summary(consumer):
    """Show a consumer's limits and how much of this month's quota is used."""
    counter = UsageCounter.objects.filter(
        key=f"consumer:{consumer.id}:month", window_start=month_start(timezone.now())
    ).first()
    return {
        "requests_per_minute": per_minute_limit(consumer),
        "monthly_quota": consumer.plan.monthly_quota if consumer.plan else None,
        "used_this_month": counter.count if counter else 0,
    }
