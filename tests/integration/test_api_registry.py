import pytest

from apps.api_registry.handlers import list_customers, list_orders, list_products
from apps.api_registry.models import Customer, Order, Product, RegisteredAPI


@pytest.mark.django_db
def test_seeded_apis_are_listed_for_authenticated_developer(
    api_client, developer, developer_password, auth_header
):
    headers = auth_header(api_client, developer.email, developer_password)
    response = api_client.get("/api/v1/apis", **headers)

    assert response.status_code == 200
    slugs = {item["slug"] for item in response.json()}
    assert slugs == {"products", "customers", "orders"}


@pytest.mark.django_db
def test_developer_cannot_register_an_api(
    api_client, developer, developer_password, auth_header
):
    headers = auth_header(api_client, developer.email, developer_password)
    response = api_client.post(
        "/api/v1/apis",
        {
            "name": "Payments API",
            "slug": "payments",
            "description": "Should be blocked",
            "endpoint_path": "/api/v1/gateway/payments",
            "http_method": "GET",
            "handler_key": "payments",
            "is_active": True,
        },
        format="json",
        **headers,
    )

    assert response.status_code == 403
    assert RegisteredAPI.objects.filter(slug="payments").exists() is False


@pytest.mark.django_db
def test_admin_can_register_and_update_an_api(
    api_client, admin_user, developer_password, auth_header
):
    headers = auth_header(api_client, admin_user.email, developer_password)
    create = api_client.post(
        "/api/v1/apis",
        {
            "name": "Payments API",
            "slug": "payments",
            "description": "Future payments API",
            "endpoint_path": "/api/v1/gateway/payments",
            "http_method": "GET",
            "handler_key": "payments",
            "is_active": True,
        },
        format="json",
        **headers,
    )

    assert create.status_code == 201
    api_id = create.json()["id"]

    update = api_client.put(
        f"/api/v1/apis/{api_id}",
        {
            "name": "Payments API",
            "slug": "payments",
            "description": "Updated payments API",
            "endpoint_path": "/api/v1/gateway/payments",
            "http_method": "GET",
            "handler_key": "payments",
            "is_active": False,
        },
        format="json",
        **headers,
    )

    assert update.status_code == 200
    assert update.json()["is_active"] is False
    assert update.json()["description"] == "Updated payments API"


@pytest.mark.django_db
def test_registry_rejects_non_gateway_endpoint_path(
    api_client, admin_user, developer_password, auth_header
):
    headers = auth_header(api_client, admin_user.email, developer_password)
    response = api_client.post(
        "/api/v1/apis",
        {
            "name": "External API",
            "slug": "external",
            "description": "Must not proxy arbitrary URLs",
            "endpoint_path": "https://example.com/data",
            "http_method": "GET",
            "handler_key": "external",
            "is_active": True,
        },
        format="json",
        **headers,
    )

    assert response.status_code == 400


@pytest.mark.django_db
def test_sample_catalog_records_and_internal_handlers_exist():
    assert Product.objects.filter(sku="SKU-1001").exists()
    assert Customer.objects.filter(email="priya.sharma@example.com").exists()
    assert Order.objects.filter(order_number="ORD-5001").exists()

    products = list_products()
    customers = list_customers()
    orders = list_orders()

    assert any(item["sku"] == "SKU-1001" for item in products)
    assert any(item["email"] == "priya.sharma@example.com" for item in customers)
    assert any(item["order_number"] == "ORD-5001" for item in orders)
    assert orders[0]["customer_email"]
