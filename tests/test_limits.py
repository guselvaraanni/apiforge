from datetime import datetime
from datetime import timezone as dt_timezone
from types import SimpleNamespace

import pytest

from apps.api_access.models import ServiceAccess
from apps.api_keys.services import generate_api_key
from apps.applications.models import Consumer
from apps.client_apps.models import ClientApp, Service
from apps.gateway.models import Plan

pytestmark = pytest.mark.django_db


def freeze(monkeypatch, minute=15):
    # Fixed time, so requests can't straddle two minutes.
    now = datetime(2026, 12, 1, 10, minute, 20, tzinfo=dt_timezone.utc)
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
