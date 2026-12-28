import pytest
from django.utils import timezone

from apps.api_keys.exceptions import APIKeyError
from apps.api_keys.services import generate_api_key, regenerate_api_key, revoke_api_key, validate_api_key
from apps.api_access.models import ApplicationAPIAccess
from apps.api_registry.models import RegisteredAPI
from apps.applications.models import DeveloperApplication


@pytest.fixture
def approved_application(developer):
    application = DeveloperApplication.objects.create(owner=developer, name="Key App")
    ApplicationAPIAccess.objects.create(
        application=application,
        registered_api=RegisteredAPI.objects.get(slug="products"),
        status=ApplicationAPIAccess.Status.APPROVED,
    )
    return application


@pytest.mark.django_db
def test_validate_api_key_accepts_active_key(approved_application):
    api_key, raw_key = generate_api_key(application=approved_application, name="Primary")
    validated = validate_api_key(raw_key)

    assert validated.id == api_key.id


@pytest.mark.django_db
def test_validate_api_key_rejects_unknown_key():
    with pytest.raises(APIKeyError) as exc:
        validate_api_key("sk_live_this_key_does_not_exist")

    assert exc.value.code == "invalid_api_key"


@pytest.mark.django_db
def test_validate_api_key_rejects_revoked_key(approved_application):
    api_key, raw_key = generate_api_key(application=approved_application, name="Primary")
    revoke_api_key(api_key)

    with pytest.raises(APIKeyError) as exc:
        validate_api_key(raw_key)

    assert exc.value.code == "api_key_revoked"


@pytest.mark.django_db
def test_validate_api_key_rejects_expired_key(approved_application):
    api_key, raw_key = generate_api_key(application=approved_application, name="Primary")
    api_key.expires_at = timezone.now() - timezone.timedelta(minutes=1)
    api_key.save(update_fields=["expires_at"])

    with pytest.raises(APIKeyError) as exc:
        validate_api_key(raw_key)

    assert exc.value.code == "api_key_expired"


@pytest.mark.django_db
def test_validate_api_key_rejects_previous_key_after_regeneration(approved_application):
    api_key, old_raw = generate_api_key(application=approved_application, name="Primary")
    _, new_raw = regenerate_api_key(api_key)

    with pytest.raises(APIKeyError) as exc:
        validate_api_key(old_raw)

    assert exc.value.code == "invalid_api_key"
    assert validate_api_key(new_raw).id == api_key.id
