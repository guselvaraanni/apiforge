import pytest

from apps.api_keys.crypto import hash_api_key
from apps.api_keys.exceptions import APIKeyError
from apps.api_keys.models import APIKey
from apps.api_keys.services import regenerate_api_key, validate_api_key
from apps.applications.models import DeveloperApplication

pytestmark = pytest.mark.django_db


def test_create_application(dev_client, developer):
    response = dev_client.post("/api/v1/applications", {"name": "My App"}, format="json")
    assert response.status_code == 201
    assert response.json()["owner_id"] == developer.id


def test_cannot_see_other_users_application(dev_client, other_developer):
    other_app = DeveloperApplication.objects.create(owner=other_developer, name="Theirs")
    assert dev_client.get(f"/api/v1/applications/{other_app.id}").status_code == 403


def test_admin_approves_access(dev_client, admin_client, application, products_api):
    created = dev_client.post(
        f"/api/v1/applications/{application.id}/access-requests",
        {"api_id": products_api.id},
        format="json",
    )
    url = f"/api/v1/access-requests/{created.json()['id']}/approve"

    assert dev_client.post(url).status_code == 403
    assert admin_client.post(url).json()["status"] == "approved"


def test_key_is_shown_once_and_stored_as_hash(dev_client, approved_app):
    url = f"/api/v1/applications/{approved_app.id}/keys"
    raw_key = dev_client.post(url, {"name": "Main"}, format="json").json()["api_key"]

    assert APIKey.objects.get().key_hash == hash_api_key(raw_key)
    listed = dev_client.get(url).json()[0]
    assert "api_key" not in listed
    assert "key_hash" not in listed


def test_regenerate_replaces_old_key(api_key):
    key, old_raw = api_key
    _, new_raw = regenerate_api_key(key)

    with pytest.raises(APIKeyError):
        validate_api_key(old_raw)
    assert validate_api_key(new_raw).id == key.id
