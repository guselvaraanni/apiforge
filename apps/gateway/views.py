import time

from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.analytics.services import record_usage
from apps.applications.models import DeveloperApplication
from apps.applications.permissions import IsApplicationOwnerOrAdmin
from apps.developers.permissions import IsSuperAdmin
from apps.gateway.exceptions import GatewayError
from apps.gateway.serializers import (
    GatewayResponseSerializer,
    RateLimitConfigurationSerializer,
)
from apps.gateway.services import dispatch_gateway_request
from apps.gateway.throttling import get_or_create_rate_limit
from config.openapi import error_responses


class GatewayDispatchView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def handle_gateway_request(self, request, api_slug):
        started = time.perf_counter()
        application = None
        registered_api = None
        api_key = None
        try:
            result = dispatch_gateway_request(request=request, api_slug=api_slug)
            response = Response(result["payload"])
            self.headers.update(result["headers"])
            application = result["application"]
            registered_api = result["registered_api"]
            api_key = result["api_key"]
            error_code = ""
            success = True
        except GatewayError as exc:
            response = Response(
                {"error": {"code": exc.code, "message": exc.message}},
                status=exc.status_code,
            )
            self.headers.update(exc.headers)
            application = exc.application
            registered_api = exc.registered_api
            api_key = exc.api_key
            error_code = exc.code
            success = False

        duration_ms = int((time.perf_counter() - started) * 1000)
        record_usage(
            request=request,
            status_code=response.status_code,
            duration_ms=duration_ms,
            success=success,
            error_code=error_code,
            application=application,
            registered_api=registered_api,
            api_key=api_key,
        )
        return response

    @extend_schema(
        summary="Call a registered API with an API key",
        auth=[{"ApiKeyAuth": []}],
        responses={
            200: GatewayResponseSerializer,
            **error_responses(401, 403, 404, 405, 429, 500),
        },
    )
    def get(self, request, api_slug):
        return self.handle_gateway_request(request, api_slug)

    # Every method uses the same path so rejected methods are logged too.
    # The registered API decides which method is actually allowed.
    post = put = patch = delete = extend_schema(exclude=True)(handle_gateway_request)


class ApplicationRateLimitView(APIView):
    permission_classes = [IsAuthenticated]

    def get_application(self, request, application_id):
        application = get_object_or_404(
            DeveloperApplication.objects.select_related("owner"),
            pk=application_id,
        )
        permission = IsApplicationOwnerOrAdmin()
        if not permission.has_object_permission(request, self, application):
            return None, Response(
                {
                    "error": {
                        "code": "permission_denied",
                        "message": permission.message,
                    }
                },
                status=403,
            )
        return application, None

    @extend_schema(
        summary="Show an application's request limits",
        responses={
            200: RateLimitConfigurationSerializer,
            **error_responses(401, 403, 404),
        },
    )
    def get(self, request, application_id):
        application, error = self.get_application(request, application_id)
        if error:
            return error
        config = get_or_create_rate_limit(application)
        return Response(RateLimitConfigurationSerializer(config).data)

    @extend_schema(
        summary="Change an application's request limits (administrator)",
        request=RateLimitConfigurationSerializer,
        responses={
            200: RateLimitConfigurationSerializer,
            **error_responses(400, 401, 403, 404),
        },
    )
    def put(self, request, application_id):
        if not IsSuperAdmin().has_permission(request, self):
            return Response(
                {
                    "error": {
                        "code": "permission_denied",
                        "message": "Administrator access is required.",
                    }
                },
                status=403,
            )
        application, error = self.get_application(request, application_id)
        if error:
            return error
        config = get_or_create_rate_limit(application)
        serializer = RateLimitConfigurationSerializer(config, data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(updated_by=request.user)
        return Response(serializer.data)
