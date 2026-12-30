import logging
from datetime import timedelta

from django.db.models import Count, Q
from django.db.models.functions import TruncDate
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from apps.analytics.masking import hide_keys, response_preview
from apps.analytics.models import ProcessStep, RequestLog
from apps.client_apps.services import visible_client_apps

logger = logging.getLogger("apiforge")


def record_request(request, request_id, response, duration_ms, context, error_code=""):
    """Save one gateway request. context holds whatever the gateway found."""
    api_key = context.get("api_key")
    log = RequestLog.objects.create(
        request_id=request_id,
        client_app=context.get("client_app"),
        consumer=api_key.consumer if api_key else None,
        endpoint=context.get("endpoint"),
        api_key=api_key,
        # The caller controls these lengths, so trim them to fit.
        end_user=hide_keys(request.headers.get("X-End-User", "").strip())[:150],
        method=request.method[:10],
        path=hide_keys(request.path)[:255],
        status=response.status_code,
        duration_ms=duration_ms,
        error_code=error_code,
        response_preview=response_preview(response),
    )
    ProcessStep.objects.bulk_create(
        ProcessStep(
            request_log=log, step=step, result=result, detail=hide_keys(detail)[:255]
        )
        for step, result, detail in context.get("steps", [])
    )
    logger.info(
        "Request %s %s %s status=%s duration_ms=%s",
        request_id, log.method, log.path, log.status, duration_ms,
    )
    return log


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


def visible_logs(user):
    # Only super admins see logs that belong to no client app.
    if user.is_super_admin:
        return RequestLog.objects.all()
    return RequestLog.objects.filter(client_app__in=visible_client_apps(user))


def usage_queryset(user, start, end):
    return visible_logs(user).filter(created_at__gte=start, created_at__lte=end)


def build_analytics_payload(logs, start, end):
    totals = logs.aggregate(
        total_requests=Count("id"),
        successful_requests=Count("id", filter=Q(status__lt=400)),
        failed_requests=Count("id", filter=Q(status__gte=400)),
    )
    per_consumer = (
        logs.exclude(consumer__isnull=True)
        .values("consumer_id", "consumer__name")
        .annotate(request_count=Count("id"))
        .order_by("-request_count", "consumer__name")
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
                "consumer_id": row["consumer_id"],
                "name": row["consumer__name"],
                "request_count": row["request_count"],
            }
            for row in per_consumer
        ],
        "usage_over_time": list(per_day),
    }
