import logging

from django.db import transaction

from apps.api_access.models import ServiceAccess
from apps.applications.models import Consumer
from apps.client_apps.models import Service

logger = logging.getLogger("apiforge")


def allowed_services(consumer):
    return Service.objects.filter(access__consumer=consumer)


def has_access(consumer, prefix):
    """Can this consumer use the service with this prefix?"""
    return ServiceAccess.objects.filter(
        consumer=consumer,
        service__client_app_id=consumer.client_app_id,
        service__prefix=prefix,
        service__is_active=True,
    ).exists()


@transaction.atomic
def set_access(consumer, services):
    """Replace the consumer's access with exactly these services."""
    # Lock the consumer so two saves at once don't clash.
    Consumer.objects.select_for_update().get(pk=consumer.pk)
    ServiceAccess.objects.filter(consumer=consumer).exclude(service__in=services).delete()
    for service in services:
        ServiceAccess.objects.get_or_create(consumer=consumer, service=service)
    logger.info("Access updated consumer=%s services=%s", consumer.id, len(services))
