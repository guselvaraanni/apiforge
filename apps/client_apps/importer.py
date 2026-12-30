"""Import and sync services and endpoints from a client app's OpenAPI file."""

import logging
import re

from django.db import transaction
from rest_framework.exceptions import ValidationError

from apps.client_apps.models import Endpoint, Service
from apps.client_apps.services import normalize_path, path_prefix
from demo_apps.common.openapi import load_openapi

logger = logging.getLogger("apiforge")


def read_endpoints(client_app):
    """Return the endpoints listed in the app's OpenAPI file."""
    if not client_app.openapi_url:
        raise ValidationError({"openapi_url": ["This client app has no OpenAPI URL."]})
    document = load_openapi(client_app.target)
    if document is None:
        raise ValidationError({"openapi_url": ["The OpenAPI file was not found."]})

    endpoints = []
    for raw_path, operations in document.get("paths", {}).items():
        path = normalize_path(raw_path)
        prefix = path_prefix(path)
        # Skip paths that can't belong to a service, such as "/".
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,100}", prefix) or len(path) > 255:
            continue

        for method, operation in operations.items():
            # This also skips entries like "parameters".
            if method.upper() not in Endpoint.Method.values:
                continue
            endpoints.append(
                {
                    "prefix": prefix,
                    "method": method.upper(),
                    "path": path,
                    "summary": operation.get("summary", "")[:255],
                }
            )
    # An empty file is probably a mistake and would mark everything removed.
    if not endpoints:
        raise ValidationError({"openapi_url": ["The OpenAPI file has no endpoints."]})
    return endpoints


@transaction.atomic
def sync_endpoints(client_app):
    """Add new endpoints and mark imported ones that are gone."""
    services_added = 0
    endpoints_added = 0
    found_ids = []

    for item in read_endpoints(client_app):
        service, created = Service.objects.get_or_create(
            client_app=client_app,
            prefix=item["prefix"],
            defaults={"name": item["prefix"].replace("-", " ").title()},
        )
        services_added += created

        # Existing endpoints keep their summary and source.
        endpoint, created = Endpoint.objects.get_or_create(
            service=service,
            method=item["method"],
            path=item["path"],
            defaults={"summary": item["summary"], "source": Endpoint.Source.IMPORTED},
        )
        endpoints_added += created
        found_ids.append(endpoint.id)

    # Manual and learned endpoints don't come from the file, so skip them.
    imported = Endpoint.objects.filter(
        service__client_app=client_app, source=Endpoint.Source.IMPORTED
    )
    removed = imported.filter(is_removed=False).exclude(id__in=found_ids)
    restored = imported.filter(is_removed=True, id__in=found_ids)

    result = {
        "services_added": services_added,
        "endpoints_added": endpoints_added,
        "endpoints_removed": removed.update(is_removed=True),
        "endpoints_restored": restored.update(is_removed=False),
    }
    logger.info("Synced client_app=%s %s", client_app.id, result)
    return result
