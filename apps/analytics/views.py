from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.analytics.serializers import AnalyticsSerializer
from apps.analytics.services import (
    build_analytics_payload,
    parse_time_range,
    usage_queryset,
)
from config.exceptions import error_body
from config.openapi import error_responses

TIME_RANGE_PARAMETERS = [
    OpenApiParameter("start", OpenApiTypes.DATETIME, description="Default: 7 days ago."),
    OpenApiParameter("end", OpenApiTypes.DATETIME, description="Default: now."),
]


class AnalyticsOverviewView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="Usage overview (super admins see all)",
        parameters=TIME_RANGE_PARAMETERS,
        responses={200: AnalyticsSerializer, **error_responses(400, 401)},
    )
    def get(self, request):
        try:
            start, end = parse_time_range(request.query_params)
        except ValueError as exc:
            return Response(error_body("validation_error", exc), status=400)
        logs = usage_queryset(request.user, start, end)
        return Response(build_analytics_payload(logs, start, end))
