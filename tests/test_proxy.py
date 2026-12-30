import pytest

from apps.client_apps.models import ClientApp
from apps.gateway.routing import clean_path

pytestmark = pytest.mark.django_db


@pytest.fixture
def shop():
    return ClientApp.objects.create(name="ShopEasy", slug="shopeasy", target="shopeasy")


def error_code(response):
    return response.json()["error"]["code"]


def test_routing(client, shop):
    assert clean_path("products//12/") == "/products/12"

    # 501 means the route was found and only forwarding is missing.
    assert client.get("/gateway/shopeasy/products/12").status_code == 501
    assert client.post("/gateway/shopeasy/products").status_code == 501

    assert error_code(client.get("/gateway/shopeasy/")) == "path_required"
    assert client.options("/gateway/shopeasy/products").status_code == 405


def test_unknown_or_disabled_app(client, shop):
    response = client.get("/gateway/nope/products")
    assert response.status_code == 404
    assert error_code(response) == "client_app_not_found"

    ClientApp.objects.update(is_active=False)
    response = client.get("/gateway/shopeasy/products")
    assert response.status_code == 403
    assert error_code(response) == "client_app_inactive"
