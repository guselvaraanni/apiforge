"""Filters and paging for log lists."""

from django.core.paginator import Paginator
from rest_framework import serializers

from apps.analytics.audit import visible_audit_logs
from apps.analytics.services import visible_logs

PAGE_SIZE = 50

# Filter name -> database lookup.
LOOKUPS = {
    "request_id": "request_id",
    "client_app": "client_app_id",
    "consumer": "consumer_id",
    "service": "endpoint__service_id",
    "endpoint": "endpoint_id",
    "method": "method__iexact",
    "status": "status",
    "path": "path__icontains",
    "end_user": "end_user__icontains",
    "start": "created_at__gte",
    "end": "created_at__lte",
}


class LogFilterSerializer(serializers.Serializer):
    request_id = serializers.UUIDField(required=False)
    client_app = serializers.IntegerField(required=False)
    consumer = serializers.IntegerField(required=False)
    service = serializers.IntegerField(required=False)
    endpoint = serializers.IntegerField(required=False)
    method = serializers.CharField(required=False)
    status = serializers.IntegerField(required=False)
    outcome = serializers.ChoiceField(choices=["success", "failed"], required=False)
    path = serializers.CharField(required=False)
    end_user = serializers.CharField(required=False)
    start = serializers.DateTimeField(required=False)
    end = serializers.DateTimeField(required=False)
    page = serializers.IntegerField(required=False, min_value=1)


def filter_logs(user, filters):
    logs = visible_logs(user).select_related("client_app", "consumer", "endpoint")
    for name, lookup in LOOKUPS.items():
        if name in filters:
            logs = logs.filter(**{lookup: filters[name]})

    if filters.get("outcome") == "success":
        logs = logs.filter(status__lt=400)
    elif filters.get("outcome") == "failed":
        logs = logs.filter(status__gte=400)
    return logs


AUDIT_LOOKUPS = {
    "client_app": "client_app_id",
    "user": "user_id",
    "action": "action__istartswith",
}


class AuditFilterSerializer(serializers.Serializer):
    client_app = serializers.IntegerField(required=False)
    user = serializers.IntegerField(required=False)
    action = serializers.CharField(required=False, help_text='For example "key."')
    page = serializers.IntegerField(required=False, min_value=1)


def filter_audit_logs(user, filters):
    logs = visible_audit_logs(user)
    for name, lookup in AUDIT_LOOKUPS.items():
        if name in filters:
            logs = logs.filter(**{lookup: filters[name]})
    return logs


def read_filters(request, serializer_class):
    # Empty values from a filter form mean "any".
    params = {k: v for k, v in request.query_params.items() if v != ""}
    filters = serializer_class(data=params)
    filters.is_valid(raise_exception=True)
    return filters.validated_data


def paginate(queryset, page_number, serializer_class):
    paginator = Paginator(queryset, PAGE_SIZE)
    page = paginator.get_page(page_number)
    return {
        "count": paginator.count,
        "page": page.number,
        "pages": paginator.num_pages,
        "results": serializer_class(page.object_list, many=True).data,
    }
