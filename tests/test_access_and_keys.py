import pytest

from apps.api_keys.crypto import hash_api_key
from apps.api_keys.exceptions import APIKeyError
from apps.api_keys.models import APIKey
from apps.api_keys.services import regenerate_api_key, validate_api_key
from apps.applications.models import Consumer
from apps.client_apps.models import ClientApp

pytestmark = pytest.mark.django_db


def test_cannot_reach_other_apps_keys(dev_client, application):
    other = ClientApp.objects.create(name="MediCare", slug="medicare", target="medicare")
    theirs = Consumer.objects.create(client_app=other, name="Theirs", email="t@example.com")
    key = APIKey.objects.create(consumer=theirs, name="K", key_prefix="sk", key_hash="x")

    assert dev_client.get(f"/api/v1/consumers/{theirs.id}/keys").status_code == 404
    assert dev_client.delete(f"/api/v1/keys/{key.id}").status_code == 404
    assert dev_client.post(f"/api/v1/keys/{key.id}/regenerate").status_code == 404


def test_key_is_shown_once_and_stored_as_hash(dev_client, approved_app):
    url = f"/api/v1/consumers/{approved_app.id}/keys"
    raw_key = dev_client.post(url, {"name": "Main"}, format="json").json()["api_key"]

    assert APIKey.objects.get().key_hash == hash_api_key(raw_key)
    listed = dev_client.get(url).json()[0]
    assert listed["consumer_id"] == approved_app.id
    assert "api_key" not in listed
    assert "key_hash" not in listed


def test_regenerate_replaces_old_key(api_key):
    key, old_raw = api_key
    _, new_raw = regenerate_api_key(key)

    with pytest.raises(APIKeyError):
        validate_api_key(old_raw)
    assert validate_api_key(new_raw).id == key.id
