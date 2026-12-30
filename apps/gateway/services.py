import logging

from django.utils import timezone

from apps.api_access.services import has_access
from apps.api_registry.handlers import get_handler
from apps.api_registry.models import RegisteredAPI
from apps.gateway.authentication import authenticate_api_key
from apps.gateway.exceptions import GatewayError
from apps.gateway.throttling import enforce_rate_limit

logger = logging.getLogger("apiforge")


def resolve_registered_api(api_slug, http_method):
    try:
        registered_api = RegisteredAPI.objects.get(slug=api_slug)
    except RegisteredAPI.DoesNotExist as exc:
        raise GatewayError(
            "Unknown gateway route.",
            code="unknown_gateway_route",
            status_code=404,
        ) from exc

    if registered_api.http_method != http_method:
        raise GatewayError(
            "HTTP method is not allowed for this API.",
            code="method_not_allowed",
            status_code=405,
            headers={"Allow": registered_api.http_method},
        )
    if not registered_api.is_active:
        raise GatewayError(
            "This API is currently inactive.",
            code="api_inactive",
            status_code=403,
        )
    if get_handler(registered_api.handler_key) is None:
        raise GatewayError(
            "No internal handler is registered for this API.",
            code="handler_not_found",
            status_code=404,
        )
    return registered_api


def dispatch_gateway_request(*, request, api_slug):
    api_key = None
    application = None
    registered_api = None
    try:
        api_key = authenticate_api_key(request)
        application = api_key.application
        registered_api = resolve_registered_api(api_slug, request.method)

        # Temporary until Phase 5: the old slug is treated as a service prefix.
        if not has_access(application, registered_api.slug):
            raise GatewayError(
                "This application does not have access to the requested API.",
                code="access_denied",
                status_code=403,
            )

        rate_limit_headers = enforce_rate_limit(application)
        handler = get_handler(registered_api.handler_key)
        payload = handler()

        api_key.last_used_at = timezone.now()
        api_key.save(update_fields=["last_used_at"])
        logger.info(
            "Gateway request completed application_id=%s api_id=%s key_id=%s path=%s",
            application.id,
            registered_api.id,
            api_key.id,
            request.path,
        )
        return {
            "payload": {
                "api": registered_api.slug,
                "application_id": application.id,
                "data": payload,
            },
            "headers": rate_limit_headers,
            "application": application,
            "registered_api": registered_api,
            "api_key": api_key,
        }
    except GatewayError as exc:
        _attach_context(exc, api_slug, application, registered_api, api_key)
        raise
    except Exception as exc:
        # The traceback stays in the server log; the client gets a generic error.
        logger.exception("Gateway request failed api_slug=%s", api_slug)
        error = GatewayError(
            "The API could not process the request.",
            code="internal_error",
            status_code=500,
        )
        _attach_context(error, api_slug, application, registered_api, api_key)
        raise error from exc


def _attach_context(error, api_slug, application, registered_api, api_key):
    """Record who called what, so failed requests can still be attributed."""
    if registered_api is None:
        registered_api = RegisteredAPI.objects.filter(slug=api_slug).first()
    error.application = application
    error.registered_api = registered_api
    error.api_key = api_key
