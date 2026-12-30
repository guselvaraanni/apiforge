from apps.client_apps.models import ClientApp, Endpoint, Service


def visible_client_apps(user):
    """Super admins see every app. Everyone else sees only their own."""
    if user.is_super_admin:
        return ClientApp.objects.all()
    # A user with no app matches nothing here.
    return ClientApp.objects.filter(pk=user.client_app_id)


def visible_services(user):
    return Service.objects.filter(client_app__in=visible_client_apps(user))


def visible_endpoints(user):
    return Endpoint.objects.filter(service__client_app__in=visible_client_apps(user))


def normalize_path(path):
    """Turn /orders/{order_id}/ and /orders/5 into /orders/{id}."""
    parts = []
    for part in path.split("/"):
        if not part:
            continue
        if part.isdigit() or (part.startswith("{") and part.endswith("}")):
            part = "{id}"
        parts.append(part)
    return "/" + "/".join(parts)


def path_prefix(path):
    """Return the first part of a path: /orders/{id} gives orders."""
    return path.strip("/").split("/")[0]
