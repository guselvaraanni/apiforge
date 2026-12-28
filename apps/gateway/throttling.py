import logging
import math
from datetime import timedelta

from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.gateway.exceptions import GatewayError
from apps.gateway.models import APIRequestCounter, RateLimitConfiguration

logger = logging.getLogger("apiforge")


def get_or_create_rate_limit(application):
    config, _ = RateLimitConfiguration.objects.get_or_create(application=application)
    return config


def window_start_for(now, window_type):
    if window_type == APIRequestCounter.WindowType.MINUTE:
        return now.replace(second=0, microsecond=0)
    return now.replace(minute=0, second=0, microsecond=0)


def window_reset_at(window_start, window_type):
    if window_type == APIRequestCounter.WindowType.MINUTE:
        return window_start + timedelta(minutes=1)
    return window_start + timedelta(hours=1)


def _lock_counter(application, window_type, window_start):
    try:
        return APIRequestCounter.objects.select_for_update().get(
            application=application,
            window_type=window_type,
            window_start=window_start,
        )
    except APIRequestCounter.DoesNotExist:
        try:
            with transaction.atomic():
                APIRequestCounter.objects.create(
                    application=application,
                    window_type=window_type,
                    window_start=window_start,
                    request_count=0,
                )
        except IntegrityError:
            pass
        return APIRequestCounter.objects.select_for_update().get(
            application=application,
            window_type=window_type,
            window_start=window_start,
        )


def enforce_rate_limit(application):
    config = get_or_create_rate_limit(application)
    if not config.is_enabled:
        return {}

    now = timezone.now()
    minute_start = window_start_for(now, APIRequestCounter.WindowType.MINUTE)
    hour_start = window_start_for(now, APIRequestCounter.WindowType.HOUR)

    with transaction.atomic():
        minute_counter = _lock_counter(
            application,
            APIRequestCounter.WindowType.MINUTE,
            minute_start,
        )
        hour_counter = _lock_counter(
            application,
            APIRequestCounter.WindowType.HOUR,
            hour_start,
        )

        minute_exceeded = minute_counter.request_count >= config.requests_per_minute
        hour_exceeded = hour_counter.request_count >= config.requests_per_hour
        if minute_exceeded or hour_exceeded:
            # The hour window never resets before the minute window, so it wins.
            reset_at = (
                window_reset_at(hour_start, APIRequestCounter.WindowType.HOUR)
                if hour_exceeded
                else window_reset_at(minute_start, APIRequestCounter.WindowType.MINUTE)
            )
            # Round up so a client that waits exactly this long is not rejected again.
            retry_after = max(math.ceil((reset_at - now).total_seconds()), 1)
            headers = {
                "Retry-After": str(retry_after),
                "X-RateLimit-Limit-Minute": str(config.requests_per_minute),
                "X-RateLimit-Remaining-Minute": str(
                    max(config.requests_per_minute - minute_counter.request_count, 0)
                ),
                "X-RateLimit-Limit-Hour": str(config.requests_per_hour),
                "X-RateLimit-Remaining-Hour": str(
                    max(config.requests_per_hour - hour_counter.request_count, 0)
                ),
            }
            logger.info(
                "Rate limit exceeded application_id=%s minute_count=%s hour_count=%s",
                application.id,
                minute_counter.request_count,
                hour_counter.request_count,
            )
            raise GatewayError(
                "Request limit exceeded.",
                code="rate_limit_exceeded",
                status_code=429,
                headers=headers,
            )

        minute_counter.request_count += 1
        hour_counter.request_count += 1
        minute_counter.save(update_fields=["request_count"])
        hour_counter.save(update_fields=["request_count"])

    return {
        "X-RateLimit-Limit-Minute": str(config.requests_per_minute),
        "X-RateLimit-Remaining-Minute": str(
            max(config.requests_per_minute - minute_counter.request_count, 0)
        ),
        "X-RateLimit-Limit-Hour": str(config.requests_per_hour),
        "X-RateLimit-Remaining-Hour": str(
            max(config.requests_per_hour - hour_counter.request_count, 0)
        ),
    }
