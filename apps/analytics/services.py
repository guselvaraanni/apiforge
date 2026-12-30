import logging
from datetime import timedelta

from django.db.models import Count, Q
from django.db.models.functions import TruncDate
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from apps.analytics.models import APIUsageLog
from apps.applications.services import visible_consumers

logger = logging.getLogger("apiforge")


def record_usage(request, status_code, duration_ms, error_code="", api_key=None):
    APIUsageLog.objects.create(
        application=api_key.consumer if api_key else None,
        api_key=api_key,
        # The caller controls these lengths, so trim them to fit.
        http_method=request.method[:10],
        request_path=request.path[:255],
        status_code=status_code,
        duration_ms=duration_ms,
        success=status_code < 400,
        error_code=error_code,
    )
    logger.info(
        "Usage recorded path=%s status=%s duration_ms=%s",
        request.path, status_code, duration_ms,
    )


def parse_time(value, name):
    parsed = parse_datetime(value)
    if parsed is None:
        raise ValueError(f"{name} must be an ISO-8601 datetime.")
    return parsed if timezone.is_aware(parsed) else timezone.make_aware(parsed)


def parse_time_range(query_params):
    end = timezone.now()
    start = end - timedelta(days=7)
    if query_params.get("start"):
        start = parse_time(query_params["start"], "start")
    if query_params.get("end"):
        end = parse_time(query_params["end"], "end")
    if start > end:
        raise ValueError("start must be earlier than or equal to end.")
    return start, end


def usage_queryset(user, start, end):
    logs = APIUsageLog.objects.filter(created_at__gte=start, created_at__lte=end)
    if user.is_super_admin:
        return logs
    return logs.filter(application__in=visible_consumers(user))


def build_analytics_payload(logs, start, end):
    totals = logs.aggregate(
        total_requests=Count("id"),
        successful_requests=Count("id", filter=Q(success=True)),
        failed_requests=Count("id", filter=Q(success=False)),
    )
    per_consumer = (
        logs.exclude(application__isnull=True)
        .values("application_id", "application__name")
        .annotate(request_count=Count("id"))
        .order_by("-request_count", "application__name")
    )
    per_day = (
        logs.annotate(day=TruncDate("created_at"))
        .values("day")
        .annotate(request_count=Count("id"))
        .order_by("day")
    )
    return {
        "start": start,
        "end": end,
        **totals,
        "requests_per_consumer": [
            {
                "consumer_id": row["application_id"],
                "name": row["application__name"],
                "request_count": row["request_count"],
            }
            for row in per_consumer
        ],
        "usage_over_time": list(per_day),
    }
