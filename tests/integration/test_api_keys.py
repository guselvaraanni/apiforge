import pytest
from django.utils import timezone

from apps.api_access.models import ApplicationAPIAccess
from apps.api_keys.crypto import hash_api_key
from apps.api_keys.models import APIKey
from apps.api_registry.models import RegisteredAPI
from apps.applications.models import DeveloperApplication
from apps.developers.models import Developer


@pytest.fixture
def application(developer):
    return DeveloperApplication.objects.create(
        owner=developer,
        name="Shopping Mobile App",
    )


@pytest.fixture
def approved_application(application):
    products_api = RegisteredAPI.objects.get(slug="products")
    ApplicationAPIAccess.objects.create(
        application=application,
        registered_api=products_api,
        status=ApplicationAPIAccess.Status.APPROVED,
    )
    return application


@pytest.mark.django_db
def test_generate_key_requires_approved_access(
    api_client, developer, developer_password, auth_header, application
):
    headers = auth_header(api_client, developer.email, developer_password)
    response = api_client.post(
        f"/api/v1/applications/{application.id}/keys",
        {"name": "Primary key"},
        format="json",
        **headers,
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "approved_access_required"


@pytest.mark.django_db
def test_generate_key_returns_raw_key_once_and_stores_hash(
    api_client, developer, developer_password, auth_header, approved_application
):
    headers = auth_header(api_client, developer.email, developer_password)
    create = api_client.post(
        f"/api/v1/applications/{approved_application.id}/keys",
        {"name": "Primary key"},
        format="json",
        **headers,
    )
    listed = api_client.get(
        f"/api/v1/applications/{approved_application.id}/keys",
        **headers,
    )

    assert create.status_code == 201
    raw_key = create.json()["api_key"]
    assert raw_key.startswith("sk_live_")
    stored = APIKey.objects.get(pk=create.json()["id"])
    assert stored.key_hash == hash_api_key(raw_key)
    assert stored.key_hash != raw_key
    assert "api_key" not in listed.json()[0]
    assert "key_hash" not in listed.json()[0]
    assert listed.json()[0]["key_prefix"] == raw_key[:16]


@pytest.mark.django_db
def test_developer_cannot_manage_foreign_application_keys(
    api_client, developer, developer_password, auth_header
):
    other = Developer.objects.create_user(
        email="other@example.com",
        password=developer_password,
        full_name="Other Developer",
    )
    foreign_app = DeveloperApplication.objects.create(owner=other, name="Other App")
    headers = auth_header(api_client, developer.email, developer_password)

    response = api_client.get(
        f"/api/v1/applications/{foreign_app.id}/keys",
        **headers,
    )

    assert response.status_code == 403


@pytest.mark.django_db
def test_revoke_key_marks_it_inactive(
    api_client, developer, developer_password, auth_header, approved_application
):
    headers = auth_header(api_client, developer.email, developer_password)
    create = api_client.post(
        f"/api/v1/applications/{approved_application.id}/keys",
        {"name": "Primary key"},
        format="json",
        **headers,
    )
    revoke = api_client.delete(f"/api/v1/keys/{create.json()['id']}", **headers)

    stored = APIKey.objects.get(pk=create.json()["id"])
    assert revoke.status_code == 200
    assert revoke.json()["is_active"] is False
    assert stored.revoked_at is not None
    assert "api_key" not in revoke.json()
    assert "key_hash" not in revoke.json()


@pytest.mark.django_db
def test_regenerate_replaces_hash_and_returns_new_raw_key(
    api_client, developer, developer_password, auth_header, approved_application
):
    headers = auth_header(api_client, developer.email, developer_password)
    create = api_client.post(
        f"/api/v1/applications/{approved_application.id}/keys",
        {"name": "Primary key"},
        format="json",
        **headers,
    )
    old_raw = create.json()["api_key"]
    regenerate = api_client.post(
        f"/api/v1/keys/{create.json()['id']}/regenerate",
        {},
        format="json",
        **headers,
    )

    stored = APIKey.objects.get(pk=create.json()["id"])
    new_raw = regenerate.json()["api_key"]
    assert regenerate.status_code == 200
    assert new_raw != old_raw
    assert stored.key_hash == hash_api_key(new_raw)
    assert stored.key_hash != hash_api_key(old_raw)


@pytest.mark.django_db
def test_expired_key_is_listed_as_inactive(
    api_client, developer, developer_password, auth_header, approved_application
):
    headers = auth_header(api_client, developer.email, developer_password)
    create = api_client.post(
        f"/api/v1/applications/{approved_application.id}/keys",
        {
            "name": "Expiring key",
            "expires_at": (timezone.now() + timezone.timedelta(days=1)).isoformat(),
        },
        format="json",
        **headers,
    )
    stored = APIKey.objects.get(pk=create.json()["id"])
    stored.expires_at = timezone.now() - timezone.timedelta(minutes=1)
    stored.save(update_fields=["expires_at"])

    listed = api_client.get(
        f"/api/v1/applications/{approved_application.id}/keys",
        **headers,
    )

    assert listed.json()[0]["is_active"] is False
