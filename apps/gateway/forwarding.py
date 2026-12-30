"""Send a checked request to the client app's target."""

import logging

from django.core.exceptions import RequestDataTooBig
from django.urls import Resolver404, resolve

from apps.gateway.exceptions import GatewayError
from demo_apps.common.openapi import DEMO_APPS

logger = logging.getLogger("apiforge")


def forward(request, client_app, path):
    """Find the matching view in the demo app and call it directly."""
    if client_app.target not in DEMO_APPS:
        raise GatewayError("This target is not available.", "target_unavailable", 502)

    try:
        match = resolve(path, urlconf=f"demo_apps.{client_app.target}.urls")
    except Resolver404:
        raise GatewayError("Endpoint not found.", "endpoint_not_found", 404) from None

    # The target doesn't need the caller's credentials.
    for header in ("HTTP_X_API_KEY", "HTTP_AUTHORIZATION", "HTTP_COOKIE"):
        request.META.pop(header, None)
    request.__dict__.pop("headers", None)
    request.COOKIES = {}

    try:
        return match.func(request, *match.args, **match.kwargs)
    except RequestDataTooBig:
        raise GatewayError("The request body is too large.", "body_too_large", 413) from None
    except Exception:
        # Details stay in the server log.
        logger.exception("Target failed app=%s path=%s", client_app.slug, path)
        raise GatewayError(
            "The target could not process the request.", "target_error", 502
        ) from None
