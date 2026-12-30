from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.analytics.log_filters import LogFilterSerializer, filter_logs, paginate
from apps.analytics.log_serializers import (
    RequestLogDetailSerializer,
    RequestLogPageSerializer,
    RequestLogSerializer,
)
from apps.analytics.services import visible_logs
from config.openapi import error_responses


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
        # Empty values from a filter form mean "any".
        params = {k: v for k, v in request.query_params.items() if v != ""}
        filters = LogFilterSerializer(data=params)
        filters.is_valid(raise_exception=True)
        logs = filter_logs(request.user, filters.validated_data)
        page = filters.validated_data.get("page", 1)
        return Response(paginate(logs, page, RequestLogSerializer))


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
