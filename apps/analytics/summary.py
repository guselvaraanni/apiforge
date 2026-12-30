"""Numbers and chart data for the dashboard overview."""

from datetime import timedelta

from django.db.models import Avg, Count, Q
from django.db.models.functions import TruncDate
from django.utils import timezone

from apps.analytics.services import visible_logs
from apps.api_keys.models import APIKey
from apps.applications.models import Consumer
from apps.client_apps.models import Endpoint, Service
from apps.client_apps.services import visible_client_apps

TOP_LIMIT = 10
FAILED = Q(status__gte=400)

# Each group maps the name in the response to a database lookup.
BY_CLIENT_APP = {"client_app_id": "client_app_id", "name": "client_app__name"}
BY_CONSUMER = {
    "consumer_id": "consumer_id",
    "name": "consumer__name",
    "client_app_name": "client_app__name",
}
BY_SERVICE = {
    "service_id": "endpoint__service_id",
    "name": "endpoint__service__name",
    "client_app_name": "client_app__name",
}
BY_ENDPOINT = {
    "endpoint_id": "endpoint_id",
    "method": "endpoint__method",
    "path": "endpoint__path",
    "client_app_name": "client_app__name",
}


def count_records(apps):
    """What exists right now, whatever time range was chosen."""
    active_keys = APIKey.objects.filter(
        Q(expires_at__isnull=True) | Q(expires_at__gt=timezone.now()),
        consumer__client_app__in=apps,
        revoked_at__isnull=True,
    )
    return {
        "client_apps": apps.count(),
        "services": Service.objects.filter(client_app__in=apps).count(),
        "endpoints": Endpoint.objects.filter(
            service__client_app__in=apps, is_removed=False
        ).count(),
        "consumers": Consumer.objects.filter(client_app__in=apps).count(),
        "active_api_keys": active_keys.count(),
    }


def request_totals(logs):
    totals = logs.aggregate(
        total_requests=Count("id"),
        successful_requests=Count("id", filter=Q(status__lt=400)),
        failed_requests=Count("id", filter=FAILED),
        rate_limited_requests=Count("id", filter=Q(status=429)),
        avg_duration_ms=Avg("duration_ms"),
    )
    total = totals["total_requests"]
    # A percentage, such as 12.5.
    totals["error_rate"] = round(totals["failed_requests"] * 100 / total, 1) if total else 0.0
    totals["avg_duration_ms"] = round(totals["avg_duration_ms"] or 0)
    return totals


def busiest(logs, columns):
    """The groups with the most requests."""
    lookups = list(columns.values())
    rows = (
        logs.values(*lookups)
        .annotate(request_count=Count("id"), failed_requests=Count("id", filter=FAILED))
        .order_by("-request_count", *lookups)[:TOP_LIMIT]
    )
    result = []
    for row in rows:
        item = {name: row[lookup] for name, lookup in columns.items()}
        item["request_count"] = row["request_count"]
        item["failed_requests"] = row["failed_requests"]
        result.append(item)
    return result


def per_status(logs):
    rows = logs.values("status").annotate(request_count=Count("id")).order_by("status")
    return list(rows)


def per_day(logs, start, end):
    rows = (
        logs.annotate(day=TruncDate("created_at"))
        .values("day")
        .annotate(request_count=Count("id"), failed_requests=Count("id", filter=FAILED))
        .order_by("day")
    )
    found = {row["day"]: row for row in rows}

    # Quiet days are included so the chart has no gaps.
    first = timezone.localdate(start)
    length = (timezone.localdate(end) - first).days + 1
    days = [first + timedelta(days=offset) for offset in range(length)]
    return [
        found.get(day, {"day": day, "request_count": 0, "failed_requests": 0})
        for day in days
    ]


def build_summary(user, start, end, client_app=None):
    apps = visible_client_apps(user)
    logs = visible_logs(user).filter(created_at__gte=start, created_at__lte=end)
    if client_app is not None:
        apps = apps.filter(pk=client_app)
        logs = logs.filter(client_app_id=client_app)

    known = logs.filter(endpoint__isnull=False)
    return {
        "start": start,
        "end": end,
        "counts": count_records(apps),
        **request_totals(logs),
        "requests_per_client_app": busiest(logs.filter(client_app__isnull=False), BY_CLIENT_APP),
        "requests_per_consumer": busiest(logs.filter(consumer__isnull=False), BY_CONSUMER),
        "requests_per_service": busiest(known, BY_SERVICE),
        "requests_per_endpoint": busiest(known, BY_ENDPOINT),
        "requests_per_status": per_status(logs),
        "usage_over_time": per_day(logs, start, end),
    }
