import pytest

from apps.api_access.services import has_access
from apps.applications.models import Consumer
from apps.client_apps.models import ClientApp, Service
from tests.conftest import client_for

pytestmark = pytest.mark.django_db


@pytest.fixture
def consumer(developer):
    app = ClientApp.objects.create(name="ShopEasy", slug="shopeasy", target="shopeasy")
    developer.client_app = app
    developer.save()
    return Consumer.objects.create(client_app=app, name="Partner", email="p@example.com")


def add_service(app, prefix):
    return Service.objects.create(client_app=app, name=prefix.title(), prefix=prefix)


def test_set_access(dev_client, consumer):
    products = add_service(consumer.client_app, "products")
    orders = add_service(consumer.client_app, "orders")
    url = f"/api/v1/consumers/{consumer.id}/access"

    body = {"services": [products.id, orders.id]}
    assert len(dev_client.put(url, body, format="json").data) == 2

    dev_client.put(url, {"services": [orders.id]}, format="json")
    assert [s["prefix"] for s in dev_client.get(url).data] == ["orders"]
    assert has_access(consumer, "orders")
    assert not has_access(consumer, "products")

    Service.objects.filter(pk=orders.pk).update(is_active=False)
    assert not has_access(consumer, "orders")


def test_access_limits(dev_client, consumer, other_developer):
    other = ClientApp.objects.create(name="MediCare", slug="medicare", target="medicare")
    doctors = add_service(other, "doctors")
    url = f"/api/v1/consumers/{consumer.id}/access"

    response = dev_client.put(url, {"services": [doctors.id]}, format="json")
    assert response.status_code == 400

    viewer = client_for(other_developer)
    assert viewer.get(url).status_code == 404

    other_developer.client_app = consumer.client_app
    other_developer.save()
    assert viewer.get(url).status_code == 200
    assert viewer.put(url, {"services": []}, format="json").status_code == 403
