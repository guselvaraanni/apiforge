"""Entry point for /gateway/<slug>/<path>."""

import logging
import time
import uuid

from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt

from apps.analytics.services import record_request
from apps.client_apps.models import Endpoint
from apps.client_apps.services import path_prefix
from apps.gateway.authentication import authenticate_api_key
from apps.gateway.exceptions import GatewayError
from apps.gateway.forwarding import forward
from apps.gateway.learning import find_endpoint, learn_endpoint
from apps.gateway.limits import check_limits
from apps.gateway.routing import check_access, check_app_active, clean_path, find_client_app
from config.exceptions import error_body

logger = logging.getLogger("apiforge")


def passed(context, detail, next_step=""):
    """Record the current step as done and move to the next one."""
    context["steps"].append((context["step"], "passed", detail))
    context["step"] = next_step


def describe_limits(headers):
    limit = int(headers["X-RateLimit-Limit"])
    text = f"{limit - int(headers['X-RateLimit-Remaining'])}/{limit} this minute"
    if "X-Quota-Limit" in headers:
        quota = int(headers["X-Quota-Limit"])
        text += f", {quota - int(headers['X-Quota-Remaining'])}/{quota} this month"
    return text


def handle_request(request, slug, path, context):
    # Things found along the way go in context, so failed requests are logged too.
    client_app = context["client_app"] = find_client_app(slug)
    check_app_active(client_app)
    passed(context, f"{client_app.name} is active", "api_key")

    api_key = context["api_key"] = authenticate_api_key(request, client_app)
    passed(context, f"Key '{api_key.name}' of {api_key.consumer.name}", "access")

    if request.method not in Endpoint.Method.values:
        raise GatewayError("This method is not allowed.", "method_not_allowed", 405)
    path = clean_path(path)
    context["endpoint"] = find_endpoint(client_app, request.method, path)
    check_access(api_key.consumer, path)
    passed(context, f"Allowed to use {path_prefix(path)}", "limits")

    limit_headers = check_limits(api_key.consumer, path)
    passed(context, describe_limits(limit_headers), "forward")

    api_key.last_used_at = timezone.now()
    api_key.save(update_fields=["last_used_at"])
    response = forward(request, client_app, path)
    for name, value in limit_headers.items():
        response[name] = value
    passed(context, f"{client_app.target} answered {response.status_code}", "learn")

    if context["endpoint"] is None:
        try:
            context["endpoint"] = learn_endpoint(
                client_app, request.method, path, response.status_code
            )
            if context["endpoint"]:
                passed(context, f"New endpoint {context['endpoint']}")
        except Exception:
            # The target already did the work, so still return its response.
            logger.exception("Could not learn endpoint app=%s path=%s", slug, path)
    return response


# Callers use API keys, not browser cookies, so CSRF checks don't apply.
@csrf_exempt
def gateway(request, slug, path=""):
    started = time.perf_counter()
    request_id = uuid.uuid4()
    context = {"step": "client_app", "steps": []}
    error_code = ""

    try:
        response = handle_request(request, slug, path, context)
    except GatewayError as exc:
        error_code = exc.code
        context["steps"].append((context["step"], "failed", exc.message))
        response = JsonResponse(error_body(exc.code, exc.message), status=exc.status_code)
        for name, value in exc.headers.items():
            response[name] = value

    # Lets a caller point to the exact request in the logs.
    response["X-Request-ID"] = str(request_id)

    duration_ms = int((time.perf_counter() - started) * 1000)
    try:
        record_request(request, request_id, response, duration_ms, context, error_code)
    except Exception:
        logger.exception("Could not record request id=%s", request_id)
    return response
