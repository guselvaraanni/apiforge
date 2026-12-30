"""Record who changed what."""

from apps.analytics.models import AuditLog
from apps.client_apps.services import visible_client_apps


def audit(user, client_app, action, target):
    # Never pass secrets or request bodies as the target.
    AuditLog.objects.create(
        user=user, client_app=client_app, action=action, target=str(target)[:255]
    )


def save_update(user, serializer, kind, client_app):
    """Save an edit and record it, noting when something is switched on or off."""
    was_active = serializer.instance.is_active
    obj = serializer.save()

    verb = "updated"
    if obj.is_active != was_active:
        verb = "enabled" if obj.is_active else "disabled"
    audit(user, client_app, f"{kind}.{verb}", obj.name)
    return obj


def visible_audit_logs(user):
    logs = AuditLog.objects.select_related("user", "client_app")
    if user.is_super_admin:
        return logs
    return logs.filter(client_app__in=visible_client_apps(user))
