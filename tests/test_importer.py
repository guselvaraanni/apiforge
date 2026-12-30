import pytest

from apps.client_apps.models import ClientApp, Endpoint, Service

pytestmark = pytest.mark.django_db

URL = "/api/v1/client-apps"
NEW_APP = {"name": "ShopEasy", "slug": "shopeasy", "target": "shopeasy"}


def test_import_when_app_is_created(admin_client):
    body = {**NEW_APP, "openapi_url": "/openapi.json"}
    app_id = admin_client.post(URL, body, format="json").data["id"]

    prefixes = list(Service.objects.values_list("prefix", flat=True))
    assert prefixes == ["customers", "orders", "products"]
    assert Endpoint.objects.filter(source="imported").count() == 11
    assert Endpoint.objects.filter(method="POST", path="/orders/{id}/cancel").exists()

    # Importing again adds nothing.
    response = admin_client.post(f"{URL}/{app_id}/import")
    assert response.data == {"services_added": 0, "endpoints_added": 0}


def test_import_later_keeps_existing_endpoints(admin_client):
    app = ClientApp.objects.create(**NEW_APP)
    url = f"{URL}/{app.id}/import"
    assert admin_client.post(url).status_code == 400

    service = Service.objects.create(client_app=app, name="Shop", prefix="products")
    manual = Endpoint.objects.create(service=service, method="GET", path="/products")
    app.openapi_url = "/openapi.json"
    app.save()

    response = admin_client.post(url)
    assert response.data == {"services_added": 2, "endpoints_added": 10}
    manual.refresh_from_db()
    assert manual.source == "manual"
