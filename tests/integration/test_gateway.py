import pytest
from django.utils import timezone

from apps.api_access.models import ApplicationAPIAccess
from apps.api_keys.services import generate_api_key, revoke_api_key
from apps.api_registry.models import RegisteredAPI
from apps.applications.models import DeveloperApplication


@pytest.fixture
def application(developer):
    return DeveloperApplication.objects.create(
        owner=developer,
        name="Shopping Mobile App",
    )


@pytest.fixture
def products_api():
    return RegisteredAPI.objects.get(slug="products")


@pytest.fixture
def approved_key(application, products_api):
    ApplicationAPIAccess.objects.create(
        application=application,
        registered_api=products_api,
        status=ApplicationAPIAccess.Status.APPROVED,
    )
    api_key, raw_key = generate_api_key(application=application, name="Gateway key")
    return api_key, raw_key


@pytest.mark.django_db
def test_gateway_returns_products_for_valid_key_and_approved_access(
    api_client, approved_key
):
    _, raw_key = approved_key
    response = api_client.get(
        "/api/v1/gateway/products",
        HTTP_X_API_KEY=raw_key,
    )

    assert response.status_code == 200
    body = response.json()
    assert body["api"] == "products"
    assert any(item["sku"] == "SKU-1001" for item in body["data"])
    assert "key_hash" not in str(body)


@pytest.mark.django_db
def test_gateway_rejects_missing_api_key(api_client):
    response = api_client.get("/api/v1/gateway/products")

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "missing_api_key"


@pytest.mark.django_db
def test_gateway_rejects_jwt_without_api_key(
    api_client, developer, developer_password, auth_header
):
    headers = auth_header(api_client, developer.email, developer_password)
    response = api_client.get("/api/v1/gateway/products", **headers)

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "missing_api_key"


@pytest.mark.django_db
def test_gateway_rejects_invalid_api_key(api_client):
    response = api_client.get(
        "/api/v1/gateway/products",
        HTTP_X_API_KEY="sk_live_this_key_is_not_real",
    )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "invalid_api_key"


@pytest.mark.django_db
def test_gateway_rejects_revoked_api_key(api_client, approved_key):
    api_key, raw_key = approved_key
    revoke_api_key(api_key)

    response = api_client.get(
        "/api/v1/gateway/products",
        HTTP_X_API_KEY=raw_key,
    )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "api_key_revoked"


@pytest.mark.django_db
def test_gateway_rejects_expired_api_key(api_client, approved_key):
    api_key, raw_key = approved_key
    api_key.expires_at = timezone.now() - timezone.timedelta(minutes=1)
    api_key.save(update_fields=["expires_at"])

    response = api_client.get(
        "/api/v1/gateway/products",
        HTTP_X_API_KEY=raw_key,
    )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "api_key_expired"


@pytest.mark.django_db
def test_gateway_rejects_key_without_approved_access(
    api_client, application, products_api
):
    ApplicationAPIAccess.objects.create(
        application=application,
        registered_api=products_api,
        status=ApplicationAPIAccess.Status.APPROVED,
    )
    _, raw_key = generate_api_key(application=application, name="Gateway key")
    customers_api = RegisteredAPI.objects.get(slug="customers")

    response = api_client.get(
        "/api/v1/gateway/customers",
        HTTP_X_API_KEY=raw_key,
    )

    assert customers_api.slug == "customers"
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "access_denied"


@pytest.mark.django_db
def test_gateway_rejects_inactive_api(api_client, approved_key, products_api):
    _, raw_key = approved_key
    products_api.is_active = False
    products_api.save(update_fields=["is_active"])

    response = api_client.get(
        "/api/v1/gateway/products",
        HTTP_X_API_KEY=raw_key,
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "api_inactive"


@pytest.mark.django_db
def test_gateway_rejects_unknown_route(api_client, approved_key):
    _, raw_key = approved_key
    response = api_client.get(
        "/api/v1/gateway/payments",
        HTTP_X_API_KEY=raw_key,
    )

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "unknown_gateway_route"


@pytest.mark.django_db
def test_gateway_updates_last_used_at(api_client, approved_key):
    api_key, raw_key = approved_key
    assert api_key.last_used_at is None

    response = api_client.get(
        "/api/v1/gateway/products",
        HTTP_X_API_KEY=raw_key,
    )
    api_key.refresh_from_db()

    assert response.status_code == 200
    assert api_key.last_used_at is not None


@pytest.mark.django_db
def test_management_endpoints_still_reject_api_keys(api_client, approved_key):
    _, raw_key = approved_key
    response = api_client.get(
        "/api/v1/applications",
        HTTP_X_API_KEY=raw_key,
    )

    assert response.status_code == 401
