import logging

from django.db import transaction
from django.utils import timezone

from apps.api_access.models import ApplicationAPIAccess
from apps.api_keys.crypto import display_prefix, generate_raw_api_key, hash_api_key
from apps.api_keys.exceptions import APIKeyError
from apps.api_keys.models import APIKey
from apps.applications.models import DeveloperApplication

logger = logging.getLogger("apiforge")

# None means "never expires", so a separate marker means "leave it unchanged".
KEEP_EXPIRATION = object()


def application_has_approved_api(application):
    return ApplicationAPIAccess.objects.filter(
        application=application,
        status=ApplicationAPIAccess.Status.APPROVED,
        registered_api__is_active=True,
    ).exists()


def generate_api_key(*, application, name, expires_at=None):
    if application.status != DeveloperApplication.Status.ACTIVE:
        raise APIKeyError(
            "Inactive applications cannot generate API keys.",
            code="application_inactive",
        )
    if not application_has_approved_api(application):
        raise APIKeyError(
            "Generate a key only after the application has approved API access.",
            code="approved_access_required",
        )

    raw_key = generate_raw_api_key()
    api_key = APIKey.objects.create(
        application=application,
        name=name,
        key_prefix=display_prefix(raw_key),
        key_hash=hash_api_key(raw_key),
        expires_at=expires_at,
    )
    logger.info(
        "API key generated id=%s application_id=%s prefix=%s",
        api_key.id,
        application.id,
        api_key.key_prefix,
    )
    return api_key, raw_key


def list_application_keys(application):
    return APIKey.objects.filter(application=application)


def revoke_api_key(api_key):
    if api_key.revoked_at is None:
        api_key.revoked_at = timezone.now()
        api_key.save(update_fields=["revoked_at"])
        logger.info("API key revoked id=%s application_id=%s", api_key.id, api_key.application_id)
    return api_key


def revoke_application_keys(application):
    now = timezone.now()
    updated = APIKey.objects.filter(
        application=application,
        revoked_at__isnull=True,
    ).update(revoked_at=now)
    if updated:
        logger.info(
            "Revoked %s API keys for application_id=%s",
            updated,
            application.id,
        )
    return updated


def regenerate_api_key(api_key, expires_at=KEEP_EXPIRATION):
    if api_key.revoked_at is not None:
        raise APIKeyError(
            "Revoked API keys cannot be regenerated.",
            code="api_key_revoked",
        )
    if api_key.application.status != DeveloperApplication.Status.ACTIVE:
        raise APIKeyError(
            "Inactive applications cannot regenerate API keys.",
            code="application_inactive",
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
        "API key regenerated id=%s application_id=%s prefix=%s",
        api_key.id,
        api_key.application_id,
        locked.key_prefix,
    )
    locked.refresh_from_db()
    return locked, raw_key


def validate_api_key(raw_key):
    if not raw_key or not raw_key.startswith("sk_live_"):
        raise APIKeyError("Invalid API key.", code="invalid_api_key")

    key_hash = hash_api_key(raw_key)
    try:
        api_key = APIKey.objects.select_related("application", "application__owner").get(
            key_hash=key_hash
        )
    except APIKey.DoesNotExist as exc:
        raise APIKeyError("Invalid API key.", code="invalid_api_key") from exc

    if api_key.revoked_at is not None:
        raise APIKeyError("API key has been revoked.", code="api_key_revoked")
    if api_key.is_expired:
        raise APIKeyError("API key has expired.", code="api_key_expired")
    if api_key.application.status != DeveloperApplication.Status.ACTIVE:
        raise APIKeyError(
            "The application that owns this API key is inactive.",
            code="application_inactive",
        )
    if not api_key.application.owner.is_active:
        raise APIKeyError(
            "The developer account that owns this API key is disabled.",
            code="owner_inactive",
        )
    return api_key
