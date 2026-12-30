import pytest

from apps.client_apps.models import ClientApp

pytestmark = pytest.mark.django_db

URL = "/api/v1/client-apps"
NEW_APP = {"name": "ShopEasy", "slug": "shopeasy", "target": "shopeasy"}


def test_manage_client_app(admin_client):
    response = admin_client.post(URL, NEW_APP, format="json")
    assert response.status_code == 201
    detail = f"{URL}/{response.data['id']}"

    assert len(admin_client.get(URL).data) == 1
    assert admin_client.get(detail).data["is_active"] is True

    changes = {"name": "Shop Easy", "is_active": False}
    response = admin_client.patch(detail, changes, format="json")
    assert response.data["name"] == "Shop Easy"
    assert response.data["is_active"] is False

    response = admin_client.patch(detail, {"slug": "other"}, format="json")
    assert response.status_code == 400


def test_invalid_client_app(admin_client):
    admin_client.post(URL, NEW_APP, format="json")

    assert admin_client.post(URL, NEW_APP, format="json").status_code == 400
    bad_slug = {**NEW_APP, "slug": "Shop_Easy"}
    assert admin_client.post(URL, bad_slug, format="json").status_code == 400
    bad_target = {**NEW_APP, "slug": "other", "target": "unknown"}
    assert admin_client.post(URL, bad_target, format="json").status_code == 400


def test_only_super_admin_can_change(dev_client):
    app = ClientApp.objects.create(**NEW_APP)
    assert dev_client.post(URL, NEW_APP, format="json").status_code == 403
    response = dev_client.patch(f"{URL}/{app.id}", {"name": "X"}, format="json")
    assert response.status_code == 403


def test_users_see_only_their_own_app(developer, dev_client):
    own = ClientApp.objects.create(**NEW_APP)
    other = ClientApp.objects.create(name="MediCare", slug="medicare", target="medicare")

    # No app linked yet.
    assert dev_client.get(URL).data == []

    developer.client_app = own
    developer.save()

    assert [app["id"] for app in dev_client.get(URL).data] == [own.id]
    assert dev_client.get(f"{URL}/{own.id}").status_code == 200
    assert dev_client.get(f"{URL}/{other.id}").status_code == 404
    assert dev_client.get("/api/v1/auth/profile").data["client_app"] == own.id
