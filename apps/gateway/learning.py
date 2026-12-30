"""Discover endpoints from live traffic."""

import logging

from apps.client_apps.models import Endpoint, Service
from apps.client_apps.services import normalize_path, path_prefix

logger = logging.getLogger("apiforge")

MAX_LEARNED = 200
# These mean the path or method doesn't exist.
IGNORED_STATUSES = (404, 405)


def track_endpoint(client_app, method, path, status_code):
    """Return the endpoint for this request, learning it if it is new."""
    # /products/12 and /products/40 both become /products/{id}.
    pattern = normalize_path(path)
    app_endpoints = Endpoint.objects.filter(service__client_app=client_app)

    endpoint = app_endpoints.filter(method=method, path=pattern).first()
    if endpoint:
        return endpoint

    if status_code in IGNORED_STATUSES or len(pattern) > 255:
        return None
    if app_endpoints.filter(source=Endpoint.Source.LEARNED).count() >= MAX_LEARNED:
        return None

    service = Service.objects.filter(client_app=client_app, prefix=path_prefix(path)).first()
    if service is None:
        return None

    # get_or_create is safe if two requests learn the same endpoint at once.
    endpoint, created = Endpoint.objects.get_or_create(
        service=service,
        method=method,
        path=pattern,
        defaults={"source": Endpoint.Source.LEARNED},
    )
    if created:
        logger.info("Learned endpoint app=%s %s %s", client_app.slug, method, pattern)
    return endpoint
