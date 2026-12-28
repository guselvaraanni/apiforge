from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest
from django.db import connections
from rest_framework.test import APIClient

from apps.api_access.models import ApplicationAPIAccess
from apps.api_keys.services import generate_api_key
from apps.api_registry.models import RegisteredAPI
from apps.applications.models import DeveloperApplication
from apps.gateway.models import APIRequestCounter, RateLimitConfiguration


@pytest.fixture(autouse=True)
def fixed_window(monkeypatch):
    """Keep every request in one window, even if the real minute rolls over."""
    fixed_now = datetime(2026, 1, 1, 10, 15, 30, tzinfo=timezone.utc)
    monkeypatch.setattr(
        "apps.gateway.throttling.timezone",
        SimpleNamespace(now=lambda: fixed_now),
    )


@pytest.fixture
def approved_gateway(developer):
    application = DeveloperApplication.objects.create(
        owner=developer,
        name="Rate Limit App",
    )
    ApplicationAPIAccess.objects.create(
        application=application,
        registered_api=RegisteredAPI.objects.get(slug="products"),
        status=ApplicationAPIAccess.Status.APPROVED,
    )
    _, raw_key = generate_api_key(application=application, name="Rate key")
    RateLimitConfiguration.objects.update_or_create(
        application=application,
        defaults={
            "requests_per_minute": 2,
            "requests_per_hour": 10,
            "is_enabled": True,
        },
    )
    return application, raw_key


@pytest.mark.django_db
def test_gateway_includes_rate_limit_headers(api_client, approved_gateway):
    _, raw_key = approved_gateway
    response = api_client.get("/api/v1/gateway/products", HTTP_X_API_KEY=raw_key)

    assert response.status_code == 200
    assert response["X-RateLimit-Limit-Minute"] == "2"
    assert response["X-RateLimit-Remaining-Minute"] == "1"


@pytest.mark.django_db
def test_gateway_returns_429_when_minute_limit_exceeded(api_client, approved_gateway):
    application, raw_key = approved_gateway
    first = api_client.get("/api/v1/gateway/products", HTTP_X_API_KEY=raw_key)
    second = api_client.get("/api/v1/gateway/products", HTTP_X_API_KEY=raw_key)
    third = api_client.get("/api/v1/gateway/products", HTTP_X_API_KEY=raw_key)

    minute_counter = APIRequestCounter.objects.get(
        application=application,
        window_type=APIRequestCounter.WindowType.MINUTE,
    )
    assert first.status_code == 200
    assert second.status_code == 200
    assert third.status_code == 429
    assert third.json()["error"]["code"] == "rate_limit_exceeded"
    assert third["Retry-After"]
    assert minute_counter.request_count == 2


@pytest.mark.django_db
def test_failed_auth_does_not_increment_counter(api_client, approved_gateway):
    application, _ = approved_gateway
    response = api_client.get("/api/v1/gateway/products")

    assert response.status_code == 401
    assert APIRequestCounter.objects.filter(application=application).count() == 0


@pytest.mark.django_db
def test_admin_can_update_rate_limit(
    api_client, admin_user, developer, developer_password, auth_header, approved_gateway
):
    application, _ = approved_gateway
    developer_headers = auth_header(api_client, developer.email, developer_password)
    admin_headers = auth_header(api_client, admin_user.email, developer_password)

    forbidden = api_client.put(
        f"/api/v1/applications/{application.id}/rate-limit",
        {
            "requests_per_minute": 5,
            "requests_per_hour": 20,
            "is_enabled": True,
        },
        format="json",
        **developer_headers,
    )
    updated = api_client.put(
        f"/api/v1/applications/{application.id}/rate-limit",
        {
            "requests_per_minute": 5,
            "requests_per_hour": 20,
            "is_enabled": True,
        },
        format="json",
        **admin_headers,
    )
    readable = api_client.get(
        f"/api/v1/applications/{application.id}/rate-limit",
        **developer_headers,
    )

    assert forbidden.status_code == 403
    assert updated.status_code == 200
    assert updated.json()["requests_per_minute"] == 5
    assert readable.json()["requests_per_hour"] == 20


@pytest.mark.django_db(transaction=True)
def test_concurrent_requests_do_not_exceed_counter(developer):
    application = DeveloperApplication.objects.create(
        owner=developer,
        name="Concurrent App",
    )
    ApplicationAPIAccess.objects.create(
        application=application,
        registered_api=RegisteredAPI.objects.get(slug="products"),
        status=ApplicationAPIAccess.Status.APPROVED,
    )
    _, raw_key = generate_api_key(application=application, name="Concurrent key")
    RateLimitConfiguration.objects.update_or_create(
        application=application,
        defaults={
            "requests_per_minute": 5,
            "requests_per_hour": 50,
            "is_enabled": True,
        },
    )

    def send_request():
        client = APIClient()
        try:
            response = client.get("/api/v1/gateway/products", HTTP_X_API_KEY=raw_key)
            return response.status_code
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=8) as executor:
        statuses = list(executor.map(lambda _: send_request(), range(8)))

    minute_counter = APIRequestCounter.objects.get(
        application=application,
        window_type=APIRequestCounter.WindowType.MINUTE,
    )
    assert statuses.count(200) == 5
    assert statuses.count(429) == 3
    assert minute_counter.request_count == 5
