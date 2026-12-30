import pytest

from apps.client_apps.models import ClientApp, Endpoint, Service

pytestmark = pytest.mark.django_db

URL = "/api/v1/client-apps"
NEW_APP = {"name": "ShopEasy", "slug": "shopeasy", "target": "shopeasy"}


def counts(services=0, added=0, removed=0, restored=0):
    return {
        "services_added": services,
        "endpoints_added": added,
        "endpoints_removed": removed,
        "endpoints_restored": restored,
    }


def test_import_when_app_is_created(admin_client):
    body = {**NEW_APP, "openapi_url": "/openapi.json"}
    app_id = admin_client.post(URL, body, format="json").data["id"]

    prefixes = list(Service.objects.values_list("prefix", flat=True))
    assert prefixes == ["customers", "orders", "products"]
    assert Endpoint.objects.filter(source="imported").count() == 11
    assert Endpoint.objects.filter(method="POST", path="/orders/{id}/cancel").exists()

    # Syncing again changes nothing.
    assert admin_client.post(f"{URL}/{app_id}/sync").data == counts()


def test_import_later_keeps_existing_endpoints(admin_client):
    app = ClientApp.objects.create(**NEW_APP)
    url = f"{URL}/{app.id}/sync"
    assert admin_client.post(url).status_code == 400

    service = Service.objects.create(client_app=app, name="Shop", prefix="products")
    manual = Endpoint.objects.create(service=service, method="GET", path="/products")
    app.openapi_url = "/openapi.json"
    app.save()

    assert admin_client.post(url).data == counts(services=2, added=10)
    manual.refresh_from_db()
    assert manual.source == "manual"


def test_sync_marks_and_restores_endpoints(admin_client, monkeypatch):
    app = ClientApp.objects.create(**NEW_APP, openapi_url="/openapi.json")
    url = f"{URL}/{app.id}/sync"
    document = {"paths": {"/orders": {"get": {}}, "/orders/old": {"get": {}}}}
    monkeypatch.setattr("apps.client_apps.importer.load_openapi", lambda name: document)
    admin_client.post(url)

    service = Service.objects.get(client_app=app)
    manual = Endpoint.objects.create(service=service, method="GET", path="/orders/mine")

    document["paths"] = {"/orders": {"get": {}}, "/orders/new": {"get": {}}}
    assert admin_client.post(url).data == counts(added=1, removed=1)
    assert Endpoint.objects.get(path="/orders/old").is_removed
    manual.refresh_from_db()
    assert not manual.is_removed

    document["paths"]["/orders/old"] = {"get": {}}
    assert admin_client.post(url).data == counts(restored=1)
    assert not Endpoint.objects.get(path="/orders/old").is_removed
