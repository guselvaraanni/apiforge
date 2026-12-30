import logging

from django.db import transaction
from django.utils import timezone

from apps.api_access.models import ServiceAccess
from apps.api_keys.crypto import display_prefix, generate_raw_api_key, hash_api_key
from apps.api_keys.exceptions import APIKeyError
from apps.api_keys.models import APIKey
from apps.applications.services import visible_consumers

logger = logging.getLogger("apiforge")

# None means "never expires", so a separate marker means "leave it unchanged".
KEEP_EXPIRATION = object()


def visible_keys(user):
    return APIKey.objects.filter(
        consumer__in=visible_consumers(user)
    ).select_related("consumer__client_app")


def check_consumer(consumer):
    """Raise an error if the consumer or its client app is disabled."""
    if not consumer.client_app.is_active:
        raise APIKeyError("This client app is disabled.", code="client_app_inactive")
    if not consumer.is_active:
        raise APIKeyError("This consumer is disabled.", code="consumer_inactive")


def generate_api_key(*, consumer, name, expires_at=None):
    """Create a key. Returns (key record, raw key)."""
    check_consumer(consumer)
    # A key with no access couldn't call anything.
    if not ServiceAccess.objects.filter(consumer=consumer, service__is_active=True).exists():
        raise APIKeyError(
            "Give this consumer access to a service before generating a key.",
            code="access_required",
        )

    raw_key = generate_raw_api_key()
    api_key = APIKey.objects.create(
        consumer=consumer,
        name=name,
        key_prefix=display_prefix(raw_key),
        key_hash=hash_api_key(raw_key),
        expires_at=expires_at,
    )
    logger.info("API key generated id=%s consumer_id=%s", api_key.id, consumer.id)
    return api_key, raw_key


def revoke_api_key(api_key):
    """Turn a key off for good."""
    now = timezone.now()
    # Only updates if still unrevoked, so two requests can't both succeed.
    updated = APIKey.objects.filter(pk=api_key.pk, revoked_at__isnull=True).update(
        revoked_at=now
    )
    if not updated:
        raise APIKeyError("This API key is already revoked.", code="api_key_revoked")

    api_key.revoked_at = now
    logger.info("API key revoked id=%s consumer_id=%s", api_key.id, api_key.consumer_id)
    return api_key


@transaction.atomic
def regenerate_api_key(api_key, expires_at=KEEP_EXPIRATION):
    """Give a key a new secret. The old one stops working at once."""
    check_consumer(api_key.consumer)

    # Lock the row so a revoke can't slip in halfway.
    key = APIKey.objects.select_for_update().get(pk=api_key.pk)
    if key.is_revoked:
        raise APIKeyError("Revoked API keys can't be regenerated.", code="api_key_revoked")

    if expires_at is not KEEP_EXPIRATION:
        key.expires_at = expires_at
    if key.is_expired:
        raise APIKeyError(
            "This API key has expired. Provide a new expires_at to regenerate it.",
            code="expiration_required",
        )

    raw_key = generate_raw_api_key()
    key.key_prefix = display_prefix(raw_key)
    key.key_hash = hash_api_key(raw_key)
    key.last_used_at = None
    key.save(update_fields=["key_prefix", "key_hash", "expires_at", "last_used_at"])

    logger.info("API key regenerated id=%s consumer_id=%s", key.id, key.consumer_id)
    return key, raw_key


def validate_api_key(raw_key, client_app=None):
    """Return the key record for a raw key, or raise an error."""
    if not raw_key or not raw_key.startswith("sk_live_"):
        raise APIKeyError("Invalid API key.", code="invalid_api_key")

    api_key = (
        APIKey.objects.select_related("consumer__client_app")
        .filter(key_hash=hash_api_key(raw_key))
        .first()
    )
    if api_key is None:
        raise APIKeyError("Invalid API key.", code="invalid_api_key")
    # Checked first, so another app's key reveals nothing about its state.
    if client_app is not None and api_key.consumer.client_app_id != client_app.id:
        raise APIKeyError("Invalid API key.", code="invalid_api_key")
    if api_key.is_revoked:
        raise APIKeyError("API key has been revoked.", code="api_key_revoked")
    if api_key.is_expired:
        raise APIKeyError("API key has expired.", code="api_key_expired")
    check_consumer(api_key.consumer)
    return api_key
