from django.shortcuts import get_object_or_404
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.analytics.services import (
    build_analytics_payload,
    parse_time_range,
    usage_queryset,
)
from apps.api_registry.models import RegisteredAPI
from apps.applications.models import DeveloperApplication
from apps.applications.permissions import IsApplicationOwnerOrAdmin
from apps.developers.permissions import IsAdminRole


def time_range_or_error(request):
    try:
        return parse_time_range(request.query_params), None
    except ValueError as exc:
        return None, Response(
            {"error": {"code": "validation_error", "message": str(exc)}},
            status=400,
        )


class AnalyticsOverviewView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        time_range, error = time_range_or_error(request)
        if error:
            return error
        start, end = time_range
        queryset = usage_queryset(user=request.user, start=start, end=end)
        return Response(build_analytics_payload(queryset, start, end))


class ApplicationAnalyticsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, application_id):
        application = get_object_or_404(
            DeveloperApplication.objects.select_related("owner"),
            pk=application_id,
        )
        permission = IsApplicationOwnerOrAdmin()
        if not permission.has_object_permission(request, self, application):
            return Response(
                {
                    "error": {
                        "code": "permission_denied",
                        "message": permission.message,
                    }
                },
                status=403,
            )
        time_range, error = time_range_or_error(request)
        if error:
            return error
        start, end = time_range
        queryset = usage_queryset(
            user=request.user,
            start=start,
            end=end,
            application=application,
        )
        payload = build_analytics_payload(queryset, start, end)
        payload["application_id"] = application.id
        payload["application_name"] = application.name
        return Response(payload)


class APIAnalyticsView(APIView):
    permission_classes = [IsAdminRole]

    def get(self, request, api_id):
        registered_api = get_object_or_404(RegisteredAPI, pk=api_id)
        time_range, error = time_range_or_error(request)
        if error:
            return error
        start, end = time_range
        queryset = usage_queryset(
            user=request.user,
            start=start,
            end=end,
            registered_api=registered_api,
        )
        payload = build_analytics_payload(queryset, start, end)
        payload["api_id"] = registered_api.id
        payload["api_slug"] = registered_api.slug
        return Response(payload)
