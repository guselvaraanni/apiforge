"""Regression tests for the Phase 9 security review."""

import logging
from datetime import datetime, timedelta
from datetime import timezone as dt_timezone
from types import SimpleNamespace

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.analytics.models import APIUsageLog
from apps.api_access.models import ApplicationAPIAccess
from apps.api_keys.models import APIKey
from apps.api_keys.services import generate_api_key
from apps.api_registry import handlers
from apps.api_registry.models import RegisteredAPI
from apps.applications.models import DeveloperApplication
from apps.developers.models import Developer
from apps.developers.serializers import RegisterSerializer
from apps.gateway.models import APIRequestCounter, RateLimitConfiguration

PRODUCTS_URL = "/api/v1/gateway/products"
FROZEN_NOW = datetime(2026, 1, 1, 10, 15, 30, tzinfo=dt_timezone.utc)


@pytest.fixture
def gateway_app(developer):
    application = DeveloperApplication.objects.create(owner=developer, name="Secure App")
    ApplicationAPIAccess.objects.create(
        application=application,
        registered_api=RegisteredAPI.objects.get(slug="products"),
        status=ApplicationAPIAccess.Status.APPROVED,
    )
    api_key, raw_key = generate_api_key(application=application, name="Secure key")
    return SimpleNamespace(application=application, api_key=api_key, raw_key=raw_key)


@pytest.fixture
def developer_headers(api_client, developer, developer_password, auth_header):
    return auth_header(api_client, developer.email, developer_password)


@pytest.fixture
def frozen_window(monkeypatch):
    monkeypatch.setattr(
        "apps.gateway.throttling.timezone",
        SimpleNamespace(now=lambda: FROZEN_NOW),
    )


# Gateway


@pytest.mark.django_db
def test_disabled_owner_account_blocks_api_keys(api_client, developer, gateway_app):
    developer.is_active = False
    developer.save(update_fields=["is_active"])

    response = api_client.get(PRODUCTS_URL, HTTP_X_API_KEY=gateway_app.raw_key)

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "owner_inactive"


@pytest.mark.django_db
def test_revoked_api_access_blocks_an_existing_key(api_client, gateway_app):
    ApplicationAPIAccess.objects.filter(application=gateway_app.application).update(
        status=ApplicationAPIAccess.Status.REVOKED
    )

    response = api_client.get(PRODUCTS_URL, HTTP_X_API_KEY=gateway_app.raw_key)

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "access_denied"


@pytest.mark.django_db
def test_overlong_gateway_path_is_rejected_cleanly():
    client = APIClient(raise_request_exception=False)

    response = client.get(f"/api/v1/gateway/{'a' * 400}")

    assert response.status_code == 401
    assert len(APIUsageLog.objects.get().request_path) <= 255


@pytest.mark.django_db
def test_handler_crash_returns_safe_error_and_is_logged(monkeypatch, gateway_app):
    def broken_handler():
        raise RuntimeError("secret database detail")

    monkeypatch.setitem(handlers.HANDLER_MAP, "products", broken_handler)
    client = APIClient(raise_request_exception=False)

    response = client.get(PRODUCTS_URL, HTTP_X_API_KEY=gateway_app.raw_key)

    assert response.status_code == 500
    assert response.json()["error"]["code"] == "internal_error"
    assert "secret database detail" not in response.content.decode()
    log = APIUsageLog.objects.get()
    assert log.success is False
    assert log.error_code == "internal_error"
    assert log.application_id == gateway_app.application.id


@pytest.mark.django_db
def test_disallowed_gateway_method_is_logged(api_client, gateway_app):
    response = api_client.post(
        PRODUCTS_URL, {}, format="json", HTTP_X_API_KEY=gateway_app.raw_key
    )

    assert response.status_code == 405
    assert APIUsageLog.objects.get().error_code == "method_not_allowed"


@pytest.mark.django_db
def test_raw_api_key_never_reaches_logs_or_usage_rows(
    api_client, caplog, developer_headers, gateway_app
):
    loggers = [logging.getLogger(name) for name in ("apiforge", "django", "django.request")]
    for logger in loggers:
        logger.addHandler(caplog.handler)
    try:
        created = api_client.post(
            f"/api/v1/applications/{gateway_app.application.id}/keys",
            {"name": "Logged key"},
            format="json",
            **developer_headers,
        )
        raw_key = created.json()["api_key"]
        api_client.get(PRODUCTS_URL, HTTP_X_API_KEY=raw_key)
        api_client.get("/api/v1/gateway/orders", HTTP_X_API_KEY=raw_key)
    finally:
        for logger in loggers:
            logger.removeHandler(caplog.handler)

    assert "API key generated" in caplog.text
    assert raw_key not in caplog.text
    assert APIUsageLog.objects.count() == 2
    assert raw_key not in str(list(APIUsageLog.objects.values()))
    assert raw_key not in str(list(APIKey.objects.values()))


# API key lifecycle


@pytest.mark.django_db
def test_deactivating_by_put_revokes_keys_permanently(
    api_client, developer_headers, gateway_app
):
    url = f"/api/v1/applications/{gateway_app.application.id}"
    for status in ("inactive", "active"):
        response = api_client.put(
            url,
            {"name": "Secure App", "status": status},
            format="json",
            **developer_headers,
        )
        assert response.status_code == 200

    response = api_client.get(PRODUCTS_URL, HTTP_X_API_KEY=gateway_app.raw_key)

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "api_key_revoked"


@pytest.mark.django_db
def test_regenerate_can_clear_expiration(api_client, developer_headers, gateway_app):
    gateway_app.api_key.expires_at = timezone.now() + timedelta(days=1)
    gateway_app.api_key.save(update_fields=["expires_at"])

    response = api_client.post(
        f"/api/v1/keys/{gateway_app.api_key.id}/regenerate",
        {"expires_at": None},
        format="json",
        **developer_headers,
    )

    assert response.status_code == 200
    assert response.json()["expires_at"] is None


@pytest.mark.django_db
def test_regenerating_expired_key_requires_new_expiration(
    api_client, developer_headers, gateway_app
):
    gateway_app.api_key.expires_at = timezone.now() - timedelta(minutes=1)
    gateway_app.api_key.save(update_fields=["expires_at"])
    url = f"/api/v1/keys/{gateway_app.api_key.id}/regenerate"

    without_expiry = api_client.post(url, {}, format="json", **developer_headers)
    with_expiry = api_client.post(
        url,
        {"expires_at": (timezone.now() + timedelta(days=1)).isoformat()},
        format="json",
        **developer_headers,
    )

    assert without_expiry.status_code == 400
    assert without_expiry.json()["error"]["code"] == "expiration_required"
    assert with_expiry.status_code == 200
    assert with_expiry.json()["is_active"] is True


@pytest.mark.django_db
def test_regenerate_rejects_non_object_body(developer_headers, gateway_app):
    client = APIClient(raise_request_exception=False)

    response = client.post(
        f"/api/v1/keys/{gateway_app.api_key.id}/regenerate",
        ["expires_at"],
        format="json",
        **developer_headers,
    )

    assert response.status_code == 400


@pytest.mark.django_db
@pytest.mark.parametrize("method,suffix", [("delete", ""), ("post", "/regenerate")])
def test_developer_cannot_change_another_developers_key(
    api_client, developer_password, auth_header, gateway_app, method, suffix
):
    Developer.objects.create_user(email="other@example.com", password=developer_password)
    headers = auth_header(api_client, "other@example.com", developer_password)
    original_hash = gateway_app.api_key.key_hash

    response = getattr(api_client, method)(
        f"/api/v1/keys/{gateway_app.api_key.id}{suffix}", **headers
    )

    gateway_app.api_key.refresh_from_db()
    assert response.status_code == 403
    assert gateway_app.api_key.revoked_at is None
    assert gateway_app.api_key.key_hash == original_hash


# Rate-limit headers


@pytest.mark.django_db
def test_retry_after_uses_hour_window_when_both_limits_are_exceeded(
    api_client, frozen_window, gateway_app
):
    RateLimitConfiguration.objects.create(
        application=gateway_app.application, requests_per_minute=1, requests_per_hour=1
    )
    api_client.get(PRODUCTS_URL, HTTP_X_API_KEY=gateway_app.raw_key)

    response = api_client.get(PRODUCTS_URL, HTTP_X_API_KEY=gateway_app.raw_key)

    assert response.status_code == 429
    assert response["Retry-After"] == "2670"


@pytest.mark.django_db
def test_hour_limit_reports_true_remaining_minute_quota(
    api_client, frozen_window, gateway_app
):
    RateLimitConfiguration.objects.create(
        application=gateway_app.application, requests_per_minute=5, requests_per_hour=5
    )
    APIRequestCounter.objects.create(
        application=gateway_app.application,
        window_type=APIRequestCounter.WindowType.HOUR,
        window_start=FROZEN_NOW.replace(minute=0, second=0),
        request_count=5,
    )

    response = api_client.get(PRODUCTS_URL, HTTP_X_API_KEY=gateway_app.raw_key)

    assert response.status_code == 429
    assert response["X-RateLimit-Remaining-Hour"] == "0"
    assert response["X-RateLimit-Remaining-Minute"] == "5"


# Developer authentication


@pytest.mark.django_db
def test_registration_rejects_password_similar_to_email(api_client):
    response = api_client.post(
        "/api/v1/auth/register",
        {
            "email": "selvaraanni@example.com",
            "password": "selvaraanni1",
            "full_name": "Test Person",
        },
        format="json",
    )

    assert response.status_code == 400
    assert "password" in response.json()["error"]["details"]


@pytest.mark.django_db
def test_simultaneous_duplicate_registration_returns_400(monkeypatch, developer):
    # Skipping the pre-check reproduces two requests passing it at the same time.
    monkeypatch.setattr(RegisterSerializer, "validate_email", lambda self, value: value)
    client = APIClient(raise_request_exception=False)

    response = client.post(
        "/api/v1/auth/register",
        {
            "email": developer.email,
            "password": "StrongPass123!",
            "full_name": "Duplicate",
        },
        format="json",
    )

    assert response.status_code == 400
    assert Developer.objects.filter(email=developer.email).count() == 1


@pytest.mark.django_db
def test_account_created_with_mixed_case_email_can_login(api_client, developer_password):
    Developer.objects.create_superuser(email="Admin@Example.com", password=developer_password)

    response = api_client.post(
        "/api/v1/auth/login",
        {"email": "Admin@Example.com", "password": developer_password},
        format="json",
    )

    assert response.status_code == 200


@pytest.mark.django_db
def test_repeated_login_attempts_are_throttled(api_client, developer):
    statuses = [
        api_client.post(
            "/api/v1/auth/login",
            {"email": developer.email, "password": "WrongPassword123!"},
            format="json",
            # A spoofed header must not give the caller a fresh quota.
            HTTP_X_FORWARDED_FOR=f"10.0.0.{attempt}",
        ).status_code
        for attempt in range(11)
    ]

    assert statuses[:10] == [401] * 10
    assert statuses[10] == 429


@pytest.mark.django_db
def test_invalid_jwt_returns_a_clear_error_code(api_client):
    response = api_client.get("/api/v1/auth/profile", HTTP_AUTHORIZATION="Bearer not-a-jwt")

    assert response.status_code == 401
    assert response.json() == {
        "error": {
            "code": "token_not_valid",
            "message": "Given token not valid for any token type",
        }
    }


@pytest.mark.django_db
def test_disabled_account_cannot_use_existing_jwt(api_client, developer, developer_headers):
    developer.is_active = False
    developer.save(update_fields=["is_active"])

    response = api_client.get("/api/v1/auth/profile", **developer_headers)

    assert response.status_code == 401
