from datetime import timedelta

import pytest
from django.utils import timezone

from apps.api_access.models import ServiceAccess
from apps.api_keys.crypto import hash_api_key
from apps.api_keys.exceptions import APIKeyError
from apps.api_keys.models import APIKey
from apps.api_keys.services import generate_api_key, validate_api_key
from apps.applications.models import Consumer
from apps.client_apps.models import ClientApp, Service

pytestmark = pytest.mark.django_db


@pytest.fixture
def consumer(developer):
    app = ClientApp.objects.create(name="ShopEasy", slug="shopeasy", target="shopeasy")
    developer.client_app = app
    developer.save()
    return Consumer.objects.create(client_app=app, name="Partner", email="p@example.com")


@pytest.fixture
def key(consumer):
    service = Service.objects.create(
        client_app=consumer.client_app, name="Products", prefix="products"
    )
    ServiceAccess.objects.create(consumer=consumer, service=service)
    return generate_api_key(consumer=consumer, name="Main")


def test_key_is_shown_once_and_stored_as_hash(dev_client, consumer, key):
    url = f"/api/v1/consumers/{consumer.id}/keys"
    response = dev_client.post(url, {"name": "Second"}, format="json")
    assert response.status_code == 201
    raw_key = response.json()["api_key"]

    saved = APIKey.objects.get(name="Second")
    assert saved.key_hash == hash_api_key(raw_key)

    listed = dev_client.get(url).json()[0]
    assert listed["consumer_id"] == consumer.id
    assert listed["status"] == "active"
    assert "api_key" not in listed
    assert "key_hash" not in listed


def test_generate_needs_access_and_active_app(dev_client, consumer):
    url = f"/api/v1/consumers/{consumer.id}/keys"
    response = dev_client.post(url, {"name": "Main"}, format="json")
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "access_required"

    ClientApp.objects.update(is_active=False)
    response = dev_client.post(url, {"name": "Main"}, format="json")
    assert response.json()["error"]["code"] == "client_app_inactive"


def test_regenerate_and_revoke(dev_client, key):
    record, old_raw = key
    regenerate = f"/api/v1/keys/{record.id}/regenerate"
    revoke = f"/api/v1/keys/{record.id}/revoke"

    # An expired key needs a new expiry date.
    APIKey.objects.update(expires_at=timezone.now() - timedelta(minutes=1))
    assert dev_client.post(regenerate).status_code == 409

    later = (timezone.now() + timedelta(days=1)).isoformat()
    body = dev_client.post(regenerate, {"expires_at": later}, format="json").json()
    assert body["status"] == "active"
    with pytest.raises(APIKeyError):
        validate_api_key(old_raw)
    assert validate_api_key(body["api_key"]).id == record.id

    assert dev_client.post(revoke).json()["status"] == "revoked"
    assert dev_client.post(revoke).status_code == 409
    assert dev_client.post(regenerate).status_code == 409


def test_cannot_reach_other_apps_keys(dev_client, consumer):
    other = ClientApp.objects.create(name="MediCare", slug="medicare", target="medicare")
    theirs = Consumer.objects.create(client_app=other, name="Theirs", email="t@example.com")
    key = APIKey.objects.create(consumer=theirs, name="K", key_prefix="sk", key_hash="x")

    assert dev_client.get(f"/api/v1/consumers/{theirs.id}/keys").status_code == 404
    assert dev_client.post(f"/api/v1/keys/{key.id}/revoke").status_code == 404
    assert dev_client.post(f"/api/v1/keys/{key.id}/regenerate").status_code == 404
