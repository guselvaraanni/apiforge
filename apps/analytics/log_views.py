from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.analytics.log_filters import (
    AuditFilterSerializer,
    LogFilterSerializer,
    filter_audit_logs,
    filter_logs,
    paginate,
)
from apps.analytics.log_serializers import (
    AuditLogPageSerializer,
    AuditLogSerializer,
    RequestLogDetailSerializer,
    RequestLogPageSerializer,
    RequestLogSerializer,
)
from apps.analytics.services import visible_logs
from config.openapi import error_responses


def read_filters(request, serializer_class):
    # Empty values from a filter form mean "any".
    params = {k: v for k, v in request.query_params.items() if v != ""}
    filters = serializer_class(data=params)
    filters.is_valid(raise_exception=True)
    return filters.validated_data


class RequestLogListView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="logs_list",
        summary="List and filter request logs",
        description="Newest first, 50 per page.",
        parameters=[LogFilterSerializer],
        responses={200: RequestLogPageSerializer, **error_responses(400, 401)},
    )
    def get(self, request):
        filters = read_filters(request, LogFilterSerializer)
        logs = filter_logs(request.user, filters)
        return Response(paginate(logs, filters.get("page", 1), RequestLogSerializer))


class RequestLogDetailView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="Show one request log with its response and steps",
        description="end_user is supplied by the consumer and is unverified.",
        responses={200: RequestLogDetailSerializer, **error_responses(401, 404)},
    )
    def get(self, request, log_id):
        log = get_object_or_404(visible_logs(request.user), pk=log_id)
        return Response(RequestLogDetailSerializer(log).data)


class AuditLogListView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        operation_id="audit_logs_list",
        summary="List changes made by admins",
        description="Newest first, 50 per page.",
        parameters=[AuditFilterSerializer],
        responses={200: AuditLogPageSerializer, **error_responses(400, 401)},
    )
    def get(self, request):
        filters = read_filters(request, AuditFilterSerializer)
        logs = filter_audit_logs(request.user, filters)
        return Response(paginate(logs, filters.get("page", 1), AuditLogSerializer))
