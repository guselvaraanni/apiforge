from datetime import timedelta

import pytest
from django.utils import timezone

from apps.analytics.models import RequestLog
from apps.api_keys.models import APIKey
from apps.applications.models import Consumer
from apps.client_apps.models import ClientApp, Endpoint, Service

pytestmark = pytest.mark.django_db

URL = "/api/v1/analytics/overview"


def add_log(app, status=200, duration_ms=10, **fields):
    return RequestLog.objects.create(
        client_app=app, method="GET", path="/gateway/x/orders",
        status=status, duration_ms=duration_ms, **fields,
    )


@pytest.fixture
def shop(developer):
    app = ClientApp.objects.create(name="ShopEasy", slug="shopeasy", target="shopeasy")
    developer.client_app = app
    developer.save()
    return app


def test_summary_numbers(dev_client, shop):
    service = Service.objects.create(client_app=shop, name="Orders", prefix="orders")
    endpoint = Endpoint.objects.create(service=service, method="GET", path="/orders")
    consumer = Consumer.objects.create(client_app=shop, name="Partner", email="p@b.com")
    APIKey.objects.create(consumer=consumer, name="Main", key_hash="a")
    APIKey.objects.create(
        consumer=consumer, name="Old", key_hash="b", revoked_at=timezone.now()
    )

    add_log(shop, consumer=consumer, endpoint=endpoint)
    add_log(shop, status=429, duration_ms=30, consumer=consumer, endpoint=endpoint)
    old = add_log(shop)
    RequestLog.objects.filter(pk=old.pk).update(
        created_at=timezone.now() - timedelta(days=30)
    )

    body = dev_client.get(URL).json()
    assert body["counts"] == {
        "client_apps": 1, "services": 1, "endpoints": 1,
        "consumers": 1, "active_api_keys": 1,
    }
    assert body["total_requests"] == 2
    assert body["rate_limited_requests"] == 1
    assert body["error_rate"] == 50.0
    assert body["avg_duration_ms"] == 20
    assert body["requests_per_service"][0]["name"] == "Orders"
    assert body["requests_per_service"][0]["failed_requests"] == 1
    assert body["requests_per_endpoint"][0]["path"] == "/orders"
    assert [row["status"] for row in body["requests_per_status"]] == [200, 429]
    assert len(body["usage_over_time"]) == 8
    assert body["usage_over_time"][0]["request_count"] == 0

    too_long = f"{URL}?start=2020-01-01T00:00:00Z&end=2026-01-01T00:00:00Z"
    assert dev_client.get(too_long).status_code == 400


def test_summary_is_separated(dev_client, admin_client, shop):
    other = ClientApp.objects.create(name="MediCare", slug="medicare", target="medicare")
    Consumer.objects.create(client_app=other, name="Clinic", email="c@b.com")
    add_log(other)

    for url in (URL, f"{URL}?client_app={other.id}"):
        body = dev_client.get(url).json()
        assert body["total_requests"] == 0 and body["error_rate"] == 0
        assert body["counts"]["consumers"] == 0

    assert admin_client.get(URL).json()["counts"]["client_apps"] == 2
    body = admin_client.get(f"{URL}?client_app={other.id}").json()
    assert body["counts"]["client_apps"] == 1 and body["total_requests"] == 1
