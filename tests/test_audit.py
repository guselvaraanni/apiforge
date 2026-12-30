import pytest

from apps.analytics.audit import audit
from apps.client_apps.models import ClientApp

pytestmark = pytest.mark.django_db

API = "/api/v1"


@pytest.fixture
def shop(developer):
    app = ClientApp.objects.create(name="ShopEasy", slug="shopeasy", target="shopeasy")
    developer.client_app = app
    developer.save()
    return app


def test_changes_are_audited(dev_client, shop):
    base = f"{API}/client-apps/{shop.id}"
    service = dev_client.post(
        f"{base}/services", {"name": "Orders", "prefix": "orders"}, format="json"
    ).data["id"]
    consumer = dev_client.post(
        f"{base}/consumers", {"name": "Partner", "email": "p@b.com"}, format="json"
    ).data["id"]
    dev_client.put(f"{API}/consumers/{consumer}/access", {"services": [service]}, format="json")
    raw_key = dev_client.post(
        f"{API}/consumers/{consumer}/keys", {"name": "Main"}, format="json"
    ).data["api_key"]
    dev_client.patch(f"{API}/services/{service}", {"is_active": False}, format="json")
    # A failed change is not recorded.
    dev_client.post(f"{base}/services", {}, format="json")

    logs = dev_client.get(f"{API}/audit-logs").json()["results"]
    assert [log["action"] for log in logs] == [
        "service.disabled", "key.created", "access.updated",
        "consumer.created", "service.created",
    ]
    assert logs[0]["target"] == "Orders"
    assert logs[0]["user_email"] == "dev@example.com"
    assert raw_key not in str(logs)

    assert dev_client.get(f"{API}/audit-logs?action=service.").json()["count"] == 2


def test_audit_logs_are_separated(dev_client, admin_client, admin_user, shop):
    other = ClientApp.objects.create(name="MediCare", slug="medicare", target="medicare")
    audit(admin_user, other, "client_app.created", "MediCare")

    assert dev_client.get(f"{API}/audit-logs").json()["count"] == 0
    assert admin_client.get(f"{API}/audit-logs").json()["count"] == 1
