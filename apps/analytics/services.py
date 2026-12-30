import logging
from datetime import timedelta

from django.db.models import Count, Q
from django.db.models.functions import TruncDate
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from apps.analytics.models import APIUsageLog

logger = logging.getLogger("apiforge")


def record_usage(
    *,
    request,
    status_code,
    duration_ms,
    success,
    error_code="",
    application=None,
    registered_api=None,
    api_key=None,
):
    # The caller controls the path length, so trim it to fit the column.
    max_path_length = APIUsageLog._meta.get_field("request_path").max_length
    request_path = request.path[:max_path_length]
    APIUsageLog.objects.create(
        application=application,
        registered_api=registered_api,
        api_key=api_key,
        http_method=request.method,
        request_path=request_path,
        status_code=status_code,
        duration_ms=max(int(duration_ms), 0),
        success=success,
        error_code=error_code,
    )
    logger.info(
        "Usage recorded path=%s status=%s duration_ms=%s success=%s error_code=%s",
        request_path,
        status_code,
        duration_ms,
        success,
        error_code,
    )


def parse_time_range(query_params):
    end = timezone.now()
    start = end - timedelta(days=7)

    raw_start = query_params.get("start")
    raw_end = query_params.get("end")
    if raw_start:
        parsed_start = parse_datetime(raw_start)
        if parsed_start is None:
            raise ValueError("start must be an ISO-8601 datetime.")
        start = parsed_start if timezone.is_aware(parsed_start) else timezone.make_aware(parsed_start)
    if raw_end:
        parsed_end = parse_datetime(raw_end)
        if parsed_end is None:
            raise ValueError("end must be an ISO-8601 datetime.")
        end = parsed_end if timezone.is_aware(parsed_end) else timezone.make_aware(parsed_end)
    if start > end:
        raise ValueError("start must be earlier than or equal to end.")
    return start, end


def usage_queryset(*, user, start, end, application=None, registered_api=None):
    queryset = APIUsageLog.objects.filter(created_at__gte=start, created_at__lte=end)
    if not getattr(user, "is_super_admin", False):
        queryset = queryset.filter(
            application__isnull=False, application__client_app_id=user.client_app_id
        )
    if application is not None:
        queryset = queryset.filter(application=application)
    if registered_api is not None:
        queryset = queryset.filter(registered_api=registered_api)
    return queryset


def build_analytics_payload(queryset, start, end):
    totals = queryset.aggregate(
        total_requests=Count("id"),
        successful_requests=Count("id", filter=Q(success=True)),
        failed_requests=Count("id", filter=Q(success=False)),
    )
    requests_per_api = list(
        queryset.exclude(registered_api__isnull=True)
        .values("registered_api_id", "registered_api__slug", "registered_api__name")
        .annotate(request_count=Count("id"))
        .order_by("-request_count", "registered_api__slug")
    )
    requests_per_application = list(
        queryset.exclude(application__isnull=True)
        .values("application_id", "application__name")
        .annotate(request_count=Count("id"))
        .order_by("-request_count", "application__name")
    )
    usage_over_time = list(
        queryset.annotate(day=TruncDate("created_at"))
        .values("day")
        .annotate(request_count=Count("id"))
        .order_by("day")
    )
    most_used_apis = requests_per_api[:5]

    return {
        "start": start,
        "end": end,
        "total_requests": totals["total_requests"],
        "successful_requests": totals["successful_requests"],
        "failed_requests": totals["failed_requests"],
        "requests_per_api": [
            {
                "api_id": row["registered_api_id"],
                "slug": row["registered_api__slug"],
                "name": row["registered_api__name"],
                "request_count": row["request_count"],
            }
            for row in requests_per_api
        ],
        "requests_per_application": [
            {
                "application_id": row["application_id"],
                "name": row["application__name"],
                "request_count": row["request_count"],
            }
            for row in requests_per_application
        ],
        "usage_over_time": [
            {
                "day": row["day"].isoformat() if row["day"] else None,
                "request_count": row["request_count"],
            }
            for row in usage_over_time
        ],
        "most_used_apis": [
            {
                "api_id": row["registered_api_id"],
                "slug": row["registered_api__slug"],
                "name": row["registered_api__name"],
                "request_count": row["request_count"],
            }
            for row in most_used_apis
        ],
    }
