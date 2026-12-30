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
    ).select_related("consumer")


def generate_api_key(*, consumer, name, expires_at=None):
    if not consumer.is_active:
        raise APIKeyError(
            "Inactive consumers cannot generate API keys.",
            code="consumer_inactive",
        )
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
    logger.info(
        "API key generated id=%s consumer_id=%s prefix=%s",
        api_key.id,
        consumer.id,
        api_key.key_prefix,
    )
    return api_key, raw_key


def revoke_api_key(api_key):
    if api_key.revoked_at is None:
        api_key.revoked_at = timezone.now()
        api_key.save(update_fields=["revoked_at"])
        logger.info("API key revoked id=%s consumer_id=%s", api_key.id, api_key.consumer_id)
    return api_key


def regenerate_api_key(api_key, expires_at=KEEP_EXPIRATION):
    if api_key.revoked_at is not None:
        raise APIKeyError(
            "Revoked API keys cannot be regenerated.",
            code="api_key_revoked",
        )
    if not api_key.consumer.is_active:
        raise APIKeyError(
            "Inactive consumers cannot regenerate API keys.",
            code="consumer_inactive",
        )

    raw_key = generate_raw_api_key()
    with transaction.atomic():
        locked = APIKey.objects.select_for_update().get(pk=api_key.pk)
        if locked.revoked_at is not None:
            raise APIKeyError(
                "Revoked API keys cannot be regenerated.",
                code="api_key_revoked",
            )
        if expires_at is not KEEP_EXPIRATION:
            locked.expires_at = expires_at
        if locked.is_expired:
            raise APIKeyError(
                "This API key has expired. Provide a new expires_at to regenerate it.",
                code="expiration_required",
            )
        locked.key_prefix = display_prefix(raw_key)
        locked.key_hash = hash_api_key(raw_key)
        locked.last_used_at = None
        locked.save(update_fields=["key_prefix", "key_hash", "expires_at", "last_used_at"])

    logger.info(
        "API key regenerated id=%s consumer_id=%s prefix=%s",
        api_key.id,
        api_key.consumer_id,
        locked.key_prefix,
    )
    locked.refresh_from_db()
    return locked, raw_key


def validate_api_key(raw_key):
    if not raw_key or not raw_key.startswith("sk_live_"):
        raise APIKeyError("Invalid API key.", code="invalid_api_key")

    key_hash = hash_api_key(raw_key)
    try:
        api_key = APIKey.objects.select_related("consumer", "consumer__client_app").get(
            key_hash=key_hash
        )
    except APIKey.DoesNotExist as exc:
        raise APIKeyError("Invalid API key.", code="invalid_api_key") from exc

    if api_key.revoked_at is not None:
        raise APIKeyError("API key has been revoked.", code="api_key_revoked")
    if api_key.is_expired:
        raise APIKeyError("API key has expired.", code="api_key_expired")
    if not api_key.consumer.is_active:
        raise APIKeyError(
            "The consumer that owns this API key is inactive.",
            code="consumer_inactive",
        )
    if not api_key.consumer.client_app.is_active:
        raise APIKeyError(
            "The client app for this API key is disabled.",
            code="client_app_inactive",
        )
    return api_key
