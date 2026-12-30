import pytest

from apps.applications.models import Consumer
from apps.client_apps.models import ClientApp
from tests.conftest import client_for

pytestmark = pytest.mark.django_db

API = "/api/v1"


@pytest.fixture
def shop(developer):
    app = ClientApp.objects.create(name="ShopEasy", slug="shopeasy", target="shopeasy")
    developer.client_app = app
    developer.save()
    return app


def test_manage_consumers(dev_client, shop):
    url = f"{API}/client-apps/{shop.id}/consumers"
    new = {"name": "Partner Store", "email": "Team@Partner.com"}

    response = dev_client.post(url, new, format="json")
    assert response.status_code == 201
    assert response.data["email"] == "team@partner.com"
    assert response.data["client_app"] == shop.id
    detail = f"{API}/consumers/{response.data['id']}"

    assert dev_client.post(url, new, format="json").status_code == 400
    assert len(dev_client.get(url).data) == 1

    changes = {"email": "team@partner.com", "is_active": False}
    response = dev_client.patch(detail, changes, format="json")
    assert response.data["is_active"] is False
    assert dev_client.get(detail).data["name"] == "Partner Store"


def test_access_to_consumers(dev_client, shop, other_developer):
    other = ClientApp.objects.create(name="MediCare", slug="medicare", target="medicare")
    theirs = Consumer.objects.create(client_app=other, name="Clinic", email="a@b.com")

    assert dev_client.get(f"{API}/client-apps/{other.id}/consumers").status_code == 404
    response = dev_client.patch(f"{API}/consumers/{theirs.id}", {"name": "X"}, format="json")
    assert response.status_code == 404

    other_developer.client_app = shop
    other_developer.save()
    viewer = client_for(other_developer)
    url = f"{API}/client-apps/{shop.id}/consumers"
    assert viewer.get(url).status_code == 200
    assert viewer.post(url, {"name": "X", "email": "x@y.com"}, format="json").status_code == 403
