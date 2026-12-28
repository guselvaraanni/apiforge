import time

from django.shortcuts import get_object_or_404
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.analytics.services import record_usage
from apps.applications.models import DeveloperApplication
from apps.applications.permissions import IsApplicationOwnerOrAdmin
from apps.developers.permissions import IsAdminRole
from apps.gateway.exceptions import GatewayError
from apps.gateway.serializers import RateLimitConfigurationSerializer
from apps.gateway.services import dispatch_gateway_request
from apps.gateway.throttling import get_or_create_rate_limit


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

    # Every method uses the same path so rejected methods are logged too.
    # The registered API decides which method is actually allowed.
    get = post = put = patch = delete = handle_gateway_request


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

    def get(self, request, application_id):
        application, error = self.get_application(request, application_id)
        if error:
            return error
        config = get_or_create_rate_limit(application)
        return Response(RateLimitConfigurationSerializer(config).data)

    def put(self, request, application_id):
        if not IsAdminRole().has_permission(request, self):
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
