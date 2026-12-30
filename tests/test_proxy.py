import pytest

from apps.api_access.models import ServiceAccess
from apps.api_keys.crypto import hash_api_key
from apps.api_keys.models import APIKey
from apps.api_keys.services import revoke_api_key
from apps.applications.models import Consumer
from apps.client_apps.models import ClientApp, Service
from apps.gateway.routing import clean_path

pytestmark = pytest.mark.django_db

RAW_KEY = "sk_live_test"


@pytest.fixture
def key():
    app = ClientApp.objects.create(name="ShopEasy", slug="shopeasy", target="shopeasy")
    consumer = Consumer.objects.create(client_app=app, name="Partner", email="p@example.com")
    service = Service.objects.create(client_app=app, name="Products", prefix="products")
    ServiceAccess.objects.create(consumer=consumer, service=service)
    return APIKey.objects.create(
        consumer=consumer, name="Main", key_prefix="sk_live_", key_hash=hash_api_key(RAW_KEY)
    )


def call(client, path, method="get", raw_key=RAW_KEY):
    return getattr(client, method)(f"/gateway/{path}", HTTP_X_API_KEY=raw_key)


def error_code(response):
    return response.json()["error"]["code"]


def test_routing(client, key):
    assert clean_path("products//12/") == "/products/12"

    # 501 means every check passed and only forwarding is missing.
    assert call(client, "shopeasy/products/12").status_code == 501
    assert call(client, "shopeasy/products", "post").status_code == 501

    assert error_code(call(client, "shopeasy/")) == "path_required"
    assert call(client, "shopeasy/products", "options").status_code == 405


def test_unknown_or_disabled_app(client, key):
    response = call(client, "nope/products")
    assert response.status_code == 404
    assert error_code(response) == "client_app_not_found"

    ClientApp.objects.update(is_active=False)
    response = call(client, "shopeasy/products")
    assert response.status_code == 403
    assert error_code(response) == "client_app_inactive"


def test_key_checks(client, key):
    # Same target, different client app.
    ClientApp.objects.create(name="Other", slug="other", target="shopeasy")

    response = call(client, "shopeasy/products", raw_key="")
    assert response.status_code == 401
    assert error_code(response) == "missing_api_key"

    response = call(client, "other/products")
    assert response.status_code == 401
    assert error_code(response) == "invalid_api_key"

    Consumer.objects.update(is_active=False)
    assert error_code(call(client, "shopeasy/products")) == "consumer_inactive"

    revoke_api_key(key)
    assert error_code(call(client, "shopeasy/products")) == "api_key_revoked"
    assert error_code(call(client, "other/products")) == "invalid_api_key"


def test_service_access(client, key):
    app = key.consumer.client_app
    Service.objects.create(client_app=app, name="Orders", prefix="orders")

    # A new path inside an allowed service is fine.
    assert call(client, "shopeasy/products/new-thing").status_code == 501

    for path in ("shopeasy/orders", "shopeasy/unknown"):
        response = call(client, path)
        assert response.status_code == 403
        assert error_code(response) == "access_denied"

    assert error_code(call(client, "shopeasy/products/../orders")) == "invalid_path"

    Service.objects.update(is_active=False)
    assert error_code(call(client, "shopeasy/products")) == "access_denied"
