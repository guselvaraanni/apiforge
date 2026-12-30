"""Entry point for /gateway/<slug>/<path>."""

from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt

from apps.client_apps.models import Endpoint
from apps.gateway.authentication import authenticate_api_key
from apps.gateway.exceptions import GatewayError
from apps.gateway.forwarding import forward
from apps.gateway.routing import check_access, clean_path, find_client_app
from config.exceptions import error_body


def handle_request(request, slug, path):
    if request.method not in Endpoint.Method.values:
        raise GatewayError("This method is not allowed.", "method_not_allowed", 405)

    client_app = find_client_app(slug)
    api_key = authenticate_api_key(request, client_app)
    path = clean_path(path)
    check_access(api_key.consumer, path)

    api_key.last_used_at = timezone.now()
    api_key.save(update_fields=["last_used_at"])
    return forward(request, client_app, path)


# Callers use API keys, not browser cookies, so CSRF checks don't apply.
@csrf_exempt
def gateway(request, slug, path=""):
    try:
        return handle_request(request, slug, path)
    except GatewayError as exc:
        response = JsonResponse(error_body(exc.code, exc.message), status=exc.status_code)
        for name, value in exc.headers.items():
            response[name] = value
        return response
