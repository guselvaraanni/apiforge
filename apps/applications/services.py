import logging

from django.db import transaction

from apps.applications.models import DeveloperApplication

logger = logging.getLogger("apiforge")


def list_applications_for_user(user):
    queryset = DeveloperApplication.objects.select_related("owner")
    if getattr(user, "is_super_admin", False):
        return queryset
    return queryset.filter(owner=user)


def create_application(*, owner, name, description=""):
    application = DeveloperApplication.objects.create(
        owner=owner,
        name=name,
        description=description,
        status=DeveloperApplication.Status.ACTIVE,
    )
    from apps.gateway.throttling import get_or_create_rate_limit

    get_or_create_rate_limit(application)
    logger.info("Application created id=%s owner_id=%s", application.id, owner.id)
    return application


def update_application(application, **fields):
    from apps.api_keys.services import revoke_application_keys

    for field, value in fields.items():
        setattr(application, field, value)
    with transaction.atomic():
        application.save()
        # Deactivating through PUT must revoke keys exactly like DELETE does.
        if application.status == DeveloperApplication.Status.INACTIVE:
            revoke_application_keys(application)
    logger.info("Application updated id=%s", application.id)
    return application


def deactivate_application(application):
    from apps.api_keys.services import revoke_application_keys

    application.status = DeveloperApplication.Status.INACTIVE
    with transaction.atomic():
        application.save(update_fields=["status", "updated_at"])
        revoke_application_keys(application)
    logger.info("Application deactivated id=%s", application.id)
    return application
