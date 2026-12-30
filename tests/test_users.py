import pytest

from apps.client_apps.models import ClientApp
from apps.developers.models import Developer
from tests.conftest import PASSWORD, client_for

pytestmark = pytest.mark.django_db

URL = "/api/v1/users"
NEW_USER = {"email": "New@Example.com", "password": PASSWORD, "full_name": "New User"}


@pytest.fixture
def shop():
    return ClientApp.objects.create(name="ShopEasy", slug="shopeasy", target="shopeasy")


def test_super_admin_creates_app_admin(admin_client, shop):
    assert admin_client.post(URL, NEW_USER, format="json").status_code == 400

    body = {**NEW_USER, "client_app": shop.id}
    response = admin_client.post(URL, body, format="json")
    assert response.status_code == 201
    assert response.data["role"] == "app_admin"
    assert response.data["client_app"] == shop.id
    assert "password" not in response.data

    assert admin_client.post(URL, body, format="json").status_code == 400


def test_app_admin_creates_viewer_in_own_app(developer, dev_client, shop, admin_user):
    assert dev_client.post(URL, NEW_USER, format="json").status_code == 403

    developer.client_app = shop
    developer.save()
    other = ClientApp.objects.create(name="MediCare", slug="medicare", target="medicare")

    body = {**NEW_USER, "client_app": other.id}
    assert dev_client.post(URL, body, format="json").status_code == 403

    response = dev_client.post(URL, {**NEW_USER, "role": "super_admin"}, format="json")
    assert response.status_code == 201
    assert response.data["role"] == "viewer"
    assert response.data["client_app"] == shop.id

    # The super admin is outside this app, so only two users show.
    assert len(dev_client.get(URL).data) == 2

    viewer = client_for(Developer.objects.get(email="new@example.com"))
    assert viewer.get(URL).status_code == 403
