import copy

import pytest
from django.http import JsonResponse

from apps.analytics.models import RequestLog
from apps.api_access.models import ServiceAccess
from apps.api_keys.crypto import hash_api_key
from apps.api_keys.models import APIKey
from apps.api_keys.services import revoke_api_key
from apps.applications.models import Consumer
from apps.client_apps.models import ClientApp, Endpoint, Service
from apps.gateway.routing import clean_path
from demo_apps.shopeasy import data, urls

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


def call(client, path, method="get", raw_key=RAW_KEY, body=None):
    return client.generic(
        method.upper(),
        f"/gateway/{path}",
        body or "",
        content_type="application/json",
        HTTP_X_API_KEY=raw_key,
    )


def error_code(response):
    return response.json()["error"]["code"]


def test_routing(client, key):
    assert clean_path("products//12/") == "/products/12"

    assert call(client, "shopeasy/products/1/").json()["name"] == "Wireless Mouse"
    assert error_code(call(client, "shopeasy/products/999")) == "not_found"
    assert error_code(call(client, "shopeasy/products/new")) == "endpoint_not_found"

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

    for path in ("shopeasy/orders", "shopeasy/unknown"):
        response = call(client, path)
        assert response.status_code == 403
        assert error_code(response) == "access_denied"

    assert error_code(call(client, "shopeasy/products/../orders")) == "invalid_path"

    Service.objects.update(is_active=False)
    assert error_code(call(client, "shopeasy/products")) == "access_denied"


def test_forwarding(client, key, monkeypatch):
    saved = copy.deepcopy(data.products)
    body = '{"name": "Webcam", "price": 2500, "stock": 5}'
    response = call(client, "shopeasy/products", "post", body=body)
    data.products[:] = saved
    assert response.status_code == 201
    key.refresh_from_db()
    assert key.last_used_at is not None

    # The target never sees the API key.
    route = urls.urlpatterns[0]
    monkeypatch.setattr(
        route, "callback", lambda request: JsonResponse(list(request.headers), safe=False)
    )
    assert "X-Api-Key" not in call(client, "shopeasy/products").json()

    monkeypatch.setattr(route, "callback", lambda request: 1 / 0)
    response = call(client, "shopeasy/products")
    assert response.status_code == 502
    assert error_code(response) == "target_error"


def test_learning_endpoints(client, key, monkeypatch):
    call(client, "shopeasy/products/999")
    call(client, "shopeasy/products", "delete")
    assert not Endpoint.objects.exists()

    call(client, "shopeasy/products/1")
    call(client, "shopeasy/products/2")
    endpoint = Endpoint.objects.get()
    assert (endpoint.method, endpoint.path, endpoint.source) == (
        "GET", "/products/{id}", "learned"
    )

    # At the limit, requests still work but nothing new is saved.
    monkeypatch.setattr("apps.gateway.learning.MAX_LEARNED", 1)
    assert call(client, "shopeasy/products").status_code == 200
    assert Endpoint.objects.count() == 1


def test_requests_are_logged(client, key, developer, dev_client):
    developer.client_app = key.consumer.client_app
    developer.save()

    response = client.get(
        "/gateway/shopeasy/products", HTTP_X_API_KEY=RAW_KEY, HTTP_X_END_USER="user-42"
    )
    call(client, "shopeasy/orders")
    call(client, "shopeasy/products", raw_key="")
    call(client, "nope/products")

    log = RequestLog.objects.get(request_id=response["X-Request-ID"])
    assert log.client_app == key.consumer.client_app
    assert log.consumer == key.consumer
    assert log.endpoint.path == "/products"
    assert log.end_user == "user-42"
    assert "Wireless Mouse" in log.response_preview

    denied = RequestLog.objects.get(status=403)
    assert denied.error_code == "access_denied" and denied.consumer == key.consumer

    steps = list(log.steps.values_list("step", "result"))
    assert steps == [
        ("client_app", "passed"),
        ("api_key", "passed"),
        ("access", "passed"),
        ("limits", "passed"),
        ("forward", "passed"),
        ("learn", "passed"),
    ]
    assert log.steps.get(step="limits").detail == "1/60 this minute"
    assert denied.steps.last().step == "access"
    assert denied.steps.last().result == "failed"

    body = dev_client.get("/api/v1/analytics/overview").json()
    # The request for an unknown app belongs to no client app.
    assert body["total_requests"] == 3
    assert body["successful_requests"] == 1
    assert body["requests_per_consumer"][0]["name"] == "Partner"
