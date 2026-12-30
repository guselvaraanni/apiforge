from datetime import datetime, timedelta
from datetime import timezone as dt_timezone
from types import SimpleNamespace

import pytest
from django.utils import timezone

from apps.analytics.models import APIUsageLog
from apps.api_keys.services import revoke_api_key
from apps.gateway.models import RateLimitConfiguration

pytestmark = pytest.mark.django_db


def call(client, raw_key, slug="products"):
    return client.get(f"/api/v1/gateway/{slug}", HTTP_X_API_KEY=raw_key)


def test_valid_key_works_and_is_logged(api_client, api_key):
    _, raw_key = api_key
    response = call(api_client, raw_key)

    assert response.status_code == 200
    assert response.json()["api"] == "products"
    assert APIUsageLog.objects.get().success is True


def test_missing_key_is_rejected(api_client):
    assert api_client.get("/api/v1/gateway/products").status_code == 401


def test_revoked_key_is_rejected(api_client, api_key):
    key, raw_key = api_key
    revoke_api_key(key)
    assert call(api_client, raw_key).json()["error"]["code"] == "api_key_revoked"


def test_expired_key_is_rejected(api_client, api_key):
    key, raw_key = api_key
    key.expires_at = timezone.now() - timedelta(minutes=1)
    key.save()
    assert call(api_client, raw_key).json()["error"]["code"] == "api_key_expired"


def test_api_without_access_is_blocked(api_client, api_key):
    _, raw_key = api_key
    assert call(api_client, raw_key, "orders").status_code == 403


def test_rate_limit_blocks_extra_requests(api_client, approved_app, api_key, monkeypatch):
    # Freeze time so both requests fall in the same minute.
    now = datetime(2026, 1, 1, 10, 15, tzinfo=dt_timezone.utc)
    monkeypatch.setattr("apps.gateway.throttling.timezone", SimpleNamespace(now=lambda: now))
    RateLimitConfiguration.objects.create(
        application=approved_app, requests_per_minute=1, requests_per_hour=10
    )
    _, raw_key = api_key

    assert call(api_client, raw_key).status_code == 200
    assert call(api_client, raw_key).status_code == 429


def test_analytics_counts_requests(api_client, dev_client, api_key):
    _, raw_key = api_key
    call(api_client, raw_key)
    call(api_client, raw_key, "orders")

    body = dev_client.get("/api/v1/analytics/overview").json()
    assert body["successful_requests"] == 1
    assert body["failed_requests"] == 1
