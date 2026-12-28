import pytest

from apps.analytics.models import APIUsageLog
from apps.api_access.models import ApplicationAPIAccess
from apps.api_keys.services import generate_api_key
from apps.api_registry.models import RegisteredAPI
from apps.applications.models import DeveloperApplication
from apps.developers.models import Developer


@pytest.fixture
def approved_gateway(developer):
    application = DeveloperApplication.objects.create(
        owner=developer,
        name="Analytics App",
    )
    products_api = RegisteredAPI.objects.get(slug="products")
    ApplicationAPIAccess.objects.create(
        application=application,
        registered_api=products_api,
        status=ApplicationAPIAccess.Status.APPROVED,
    )
    api_key, raw_key = generate_api_key(application=application, name="Analytics key")
    return application, products_api, api_key, raw_key


@pytest.mark.django_db
def test_successful_gateway_request_is_logged(api_client, approved_gateway):
    application, products_api, api_key, raw_key = approved_gateway
    response = api_client.get("/api/v1/gateway/products", HTTP_X_API_KEY=raw_key)

    log = APIUsageLog.objects.get()
    assert response.status_code == 200
    assert log.application_id == application.id
    assert log.registered_api_id == products_api.id
    assert log.api_key_id == api_key.id
    assert log.success is True
    assert log.status_code == 200
    assert log.duration_ms >= 0
    assert log.request_path == "/api/v1/gateway/products"
    assert raw_key not in log.request_path
    assert raw_key not in log.error_code


@pytest.mark.django_db
def test_failed_gateway_request_is_logged_without_raw_key(api_client):
    raw_key = "sk_live_this_should_never_be_stored"
    response = api_client.get("/api/v1/gateway/products", HTTP_X_API_KEY=raw_key)

    log = APIUsageLog.objects.get()
    assert response.status_code == 401
    assert log.success is False
    assert log.error_code == "invalid_api_key"
    assert log.application_id is None
    stored_values = " ".join(
        str(value)
        for value in [
            log.http_method,
            log.request_path,
            log.status_code,
            log.error_code,
        ]
    )
    assert raw_key not in stored_values


@pytest.mark.django_db
def test_overview_counts_success_and_failure(
    api_client, developer, developer_password, auth_header, approved_gateway
):
    _, _, _, raw_key = approved_gateway
    api_client.get("/api/v1/gateway/products", HTTP_X_API_KEY=raw_key)
    api_client.get("/api/v1/gateway/customers", HTTP_X_API_KEY=raw_key)

    headers = auth_header(api_client, developer.email, developer_password)
    response = api_client.get("/api/v1/analytics/overview", **headers)

    assert response.status_code == 200
    body = response.json()
    assert body["total_requests"] == 2
    assert body["successful_requests"] == 1
    assert body["failed_requests"] == 1
    assert body["most_used_apis"][0]["slug"] in {"products", "customers"}


@pytest.mark.django_db
def test_developer_cannot_view_another_applications_analytics(
    api_client, developer, developer_password, auth_header
):
    other = Developer.objects.create_user(
        email="other-analytics@example.com",
        password=developer_password,
        full_name="Other Developer",
    )
    foreign_app = DeveloperApplication.objects.create(owner=other, name="Foreign App")
    headers = auth_header(api_client, developer.email, developer_password)

    response = api_client.get(
        f"/api/v1/analytics/applications/{foreign_app.id}",
        **headers,
    )

    assert response.status_code == 403


@pytest.mark.django_db
def test_admin_can_view_api_analytics(
    api_client, admin_user, developer_password, auth_header, approved_gateway
):
    _, products_api, _, raw_key = approved_gateway
    api_client.get("/api/v1/gateway/products", HTTP_X_API_KEY=raw_key)
    headers = auth_header(api_client, admin_user.email, developer_password)

    response = api_client.get(f"/api/v1/analytics/apis/{products_api.id}", **headers)

    assert response.status_code == 200
    assert response.json()["api_slug"] == "products"
    assert response.json()["total_requests"] >= 1


@pytest.mark.django_db
def test_developer_cannot_view_api_analytics(
    api_client, developer, developer_password, auth_header, approved_gateway
):
    _, products_api, _, _ = approved_gateway
    headers = auth_header(api_client, developer.email, developer_password)
    response = api_client.get(f"/api/v1/analytics/apis/{products_api.id}", **headers)

    assert response.status_code == 403
