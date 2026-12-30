from datetime import datetime
from datetime import timezone as dt_timezone
from types import SimpleNamespace

import pytest

from apps.api_access.models import ServiceAccess
from apps.api_keys.services import generate_api_key
from apps.applications.models import Consumer
from apps.client_apps.models import ClientApp, Service
from apps.gateway.models import Plan, RateLimit, UsageCounter

pytestmark = pytest.mark.django_db


def freeze(monkeypatch, minute=15, month=11):
    # Fixed time, so requests can't straddle two minutes.
    now = datetime(2026, month, 1, 10, minute, 20, tzinfo=dt_timezone.utc)
    monkeypatch.setattr("apps.gateway.limits.timezone", SimpleNamespace(now=lambda: now))


@pytest.fixture
def consumer(monkeypatch):
    freeze(monkeypatch)
    app = ClientApp.objects.create(name="ShopEasy", slug="shopeasy", target="shopeasy")
    consumer = Consumer.objects.create(client_app=app, name="Partner", email="p@example.com")
    service = Service.objects.create(client_app=app, name="Products", prefix="products")
    ServiceAccess.objects.create(consumer=consumer, service=service)
    return consumer


def call(client, raw_key):
    return client.get("/gateway/shopeasy/products", HTTP_X_API_KEY=raw_key)


def test_plan_limit(client, consumer, monkeypatch):
    consumer.plan = Plan.objects.create(
        client_app=consumer.client_app, name="Free", requests_per_minute=2
    )
    consumer.save()
    _, raw_key = generate_api_key(consumer=consumer, name="Main")

    assert call(client, raw_key)["X-RateLimit-Remaining"] == "1"
    assert call(client, raw_key)["X-RateLimit-Remaining"] == "0"

    response = call(client, raw_key)
    assert response.status_code == 429
    assert response.json()["error"]["code"] == "rate_limit_exceeded"
    assert response["Retry-After"] == "40"

    freeze(monkeypatch, minute=16)
    assert call(client, raw_key).status_code == 200


def test_default_limit(client, consumer):
    _, raw_key = generate_api_key(consumer=consumer, name="Main")
    assert call(client, raw_key)["X-RateLimit-Limit"] == "60"


def test_service_limit(client, consumer):
    app = consumer.client_app
    RateLimit.objects.create(service=app.services.get(), requests_per_minute=1)
    orders = Service.objects.create(client_app=app, name="Orders", prefix="orders")
    ServiceAccess.objects.create(consumer=consumer, service=orders)
    _, raw_key = generate_api_key(consumer=consumer, name="Main")

    assert call(client, raw_key)["X-RateLimit-Limit"] == "1"
    response = call(client, raw_key)
    assert response.status_code == 429
    assert "service" in response.json()["error"]["message"]

    # The rejected request didn't count, and other services still work.
    assert UsageCounter.objects.get(key=f"consumer:{consumer.id}").count == 1
    response = client.get("/gateway/shopeasy/orders", HTTP_X_API_KEY=raw_key)
    assert response.status_code == 200


def test_monthly_quota(client, consumer, monkeypatch):
    consumer.plan = Plan.objects.create(
        client_app=consumer.client_app, name="Free", requests_per_minute=10, monthly_quota=2
    )
    consumer.save()
    _, raw_key = generate_api_key(consumer=consumer, name="Main")

    assert call(client, raw_key)["X-Quota-Remaining"] == "1"
    freeze(monkeypatch, minute=30)
    assert call(client, raw_key)["X-Quota-Remaining"] == "0"

    response = call(client, raw_key)
    assert response.status_code == 429
    assert response.json()["error"]["code"] == "quota_exceeded"

    freeze(monkeypatch, month=12)
    assert call(client, raw_key)["X-Quota-Remaining"] == "1"
