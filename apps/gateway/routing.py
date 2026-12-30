"""Find where a gateway request should go."""

from apps.api_access.services import has_access
from apps.client_apps.models import ClientApp
from apps.client_apps.services import path_prefix
from apps.gateway.exceptions import GatewayError


def find_client_app(slug):
    """Return the active client app for this slug."""
    client_app = ClientApp.objects.filter(slug=slug).first()
    if client_app is None:
        raise GatewayError("Unknown client app.", "client_app_not_found", 404)
    if not client_app.is_active:
        raise GatewayError("This client app is disabled.", "client_app_inactive", 403)
    return client_app


def clean_path(path):
    """Turn 'products/12/' into '/products/12'."""
    parts = [part for part in path.split("/") if part]
    if not parts:
        raise GatewayError("Add a path after the client app.", "path_required", 404)
    # Stops /products/../orders from slipping into another service.
    if "." in parts or ".." in parts:
        raise GatewayError("This path is not allowed.", "invalid_path", 400)
    return "/" + "/".join(parts)


def check_access(consumer, path):
    """Allow the request only if the consumer may use this service."""
    # Unknown and disabled services are refused the same way.
    if not has_access(consumer, path_prefix(path)):
        raise GatewayError("You don't have access to this service.", "access_denied", 403)
