from types import SimpleNamespace

import pytest

from apps.client_apps.models import ClientApp
from apps.developers.models import Developer
from apps.developers.permissions import IsAppAdmin
from tests.conftest import client_for

pytestmark = pytest.mark.django_db


def test_default_roles(other_developer, admin_user):
    assert other_developer.is_viewer
    assert admin_user.is_super_admin


def test_super_admin_only_endpoint(dev_client, admin_client):
    body = {"name": "ShopEasy", "slug": "shopeasy", "target": "shopeasy"}
    url = "/api/v1/client-apps"
    assert dev_client.post(url, body, format="json").status_code == 403
    assert admin_client.post(url, body, format="json").status_code == 201


def test_app_admin_permission(developer, other_developer):
    check = IsAppAdmin().has_permission
    assert check(SimpleNamespace(user=developer), None) is True
    assert check(SimpleNamespace(user=other_developer), None) is False


def test_viewer_can_read_but_not_write():
    app = ClientApp.objects.create(name="ShopEasy", slug="shopeasy", target="shopeasy")
    viewer = client_for(
        Developer.objects.create_user(email="viewer@example.com", client_app=app)
    )
    url = f"/api/v1/client-apps/{app.id}/services"
    assert viewer.get(url).status_code == 200
    response = viewer.post(url, {"name": "Orders", "prefix": "orders"}, format="json")
    assert response.status_code == 403
