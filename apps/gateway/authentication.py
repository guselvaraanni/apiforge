from apps.gateway.exceptions import GatewayError
from apps.api_keys.exceptions import APIKeyError
from apps.api_keys.services import validate_api_key


def extract_api_key(request):
    raw_key = request.headers.get("X-API-Key", "").strip()
    if not raw_key:
        raise GatewayError(
            "X-API-Key header is required.",
            code="missing_api_key",
            status_code=401,
        )
    return raw_key


def authenticate_api_key(request, client_app=None):
    """Return the caller's key. With client_app, the key must belong to it."""
    raw_key = extract_api_key(request)
    try:
        return validate_api_key(raw_key, client_app)
    except APIKeyError as exc:
        status_code = 403 if exc.code in {"consumer_inactive", "client_app_inactive"} else 401
        raise GatewayError(exc.message, code=exc.code, status_code=status_code) from exc
