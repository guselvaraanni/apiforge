import pytest

from apps.client_apps.models import ClientApp, Endpoint, Service
from tests.conftest import client_for

pytestmark = pytest.mark.django_db

API = "/api/v1"


@pytest.fixture
def shop(developer):
    app = ClientApp.objects.create(name="ShopEasy", slug="shopeasy", target="shopeasy")
    developer.client_app = app
    developer.save()
    return app


def test_manage_services_and_endpoints(dev_client, shop):
    services = f"{API}/client-apps/{shop.id}/services"
    new = {"name": "Orders", "prefix": "orders"}

    response = dev_client.post(services, new, format="json")
    assert response.status_code == 201
    service = f"{API}/services/{response.data['id']}"
    assert dev_client.post(services, new, format="json").status_code == 400

    response = dev_client.patch(service, {"is_active": False}, format="json")
    assert response.data["is_active"] is False

    endpoints = f"{service}/endpoints"
    response = dev_client.post(
        endpoints, {"method": "GET", "path": "/orders/12/"}, format="json"
    )
    assert response.status_code == 201
    assert response.data["path"] == "/orders/{id}"
    assert response.data["source"] == "manual"
    endpoint = f"{API}/endpoints/{response.data['id']}"

    for bad_path in ("/orders/{order_id}", "/products"):
        body = {"method": "GET", "path": bad_path}
        assert dev_client.post(endpoints, body, format="json").status_code == 400

    response = dev_client.patch(endpoint, {"summary": "Get an order"}, format="json")
    assert response.data["summary"] == "Get an order"
    assert len(dev_client.get(endpoints).data) == 1

    assert dev_client.delete(endpoint).status_code == 204
    assert dev_client.delete(service).status_code == 204
    assert dev_client.get(services).data == []


def test_access_to_services(dev_client, shop, other_developer):
    service = Service.objects.create(client_app=shop, name="Orders", prefix="orders")
    endpoint = Endpoint.objects.create(service=service, method="GET", path="/orders")
    urls = [f"{API}/services/{service.id}", f"{API}/endpoints/{endpoint.id}"]

    # A user from another app can't see them.
    outsider = client_for(other_developer)
    assert outsider.get(f"{API}/client-apps/{shop.id}/services").status_code == 404
    for url in urls:
        assert outsider.get(url).status_code == 404

    # A viewer of this app can only read.
    other_developer.client_app = shop
    other_developer.save()
    for url in urls:
        assert outsider.get(url).status_code == 200
        assert outsider.delete(url).status_code == 403
