from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.gateway.exceptions import GatewayError
from apps.gateway.services import dispatch_gateway_request


class GatewayDispatchView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request, api_slug):
        try:
            payload = dispatch_gateway_request(request=request, api_slug=api_slug)
        except GatewayError as exc:
            return Response(
                {"error": {"code": exc.code, "message": exc.message}},
                status=exc.status_code,
            )
        return Response(payload)
