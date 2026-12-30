import pytest

from apps.analytics.models import ProcessStep, RequestLog
from apps.applications.models import Consumer
from apps.client_apps.models import ClientApp

pytestmark = pytest.mark.django_db

URL = "/api/v1/logs"


def add_log(app, status=200, **fields):
    return RequestLog.objects.create(
        client_app=app, method="GET", path="/gateway/x/products",
        status=status, duration_ms=5, **fields,
    )


@pytest.fixture
def shop(developer):
    app = ClientApp.objects.create(name="ShopEasy", slug="shopeasy", target="shopeasy")
    developer.client_app = app
    developer.save()
    return app


def test_filter_and_view_logs(dev_client, shop):
    consumer = Consumer.objects.create(client_app=shop, name="Partner", email="p@b.com")
    good = add_log(shop, consumer=consumer, end_user="user-42", response_preview="[]")
    ProcessStep.objects.create(request_log=good, step="api_key", result="passed")
    add_log(shop, status=429)

    body = dev_client.get(URL).json()
    assert body["count"] == 2 and body["results"][0]["status"] == 429

    for query in (
        f"consumer={consumer.id}", "status=200", "outcome=success",
        "end_user=USER", f"request_id={good.request_id}",
    ):
        results = dev_client.get(f"{URL}?{query}&method=").json()["results"]
        assert [r["id"] for r in results] == [good.id], query

    assert dev_client.get(f"{URL}?status=abc").status_code == 400

    detail = dev_client.get(f"{URL}/{good.id}").json()
    assert detail["consumer_name"] == "Partner"
    assert detail["response_preview"] == "[]"
    assert detail["steps"][0]["step"] == "api_key"


def test_logs_are_separated(dev_client, admin_client, shop):
    other = ClientApp.objects.create(name="MediCare", slug="medicare", target="medicare")
    theirs = add_log(other)
    add_log(None, status=404)

    assert dev_client.get(URL).json()["count"] == 0
    assert dev_client.get(f"{URL}?client_app={other.id}").json()["count"] == 0
    assert dev_client.get(f"{URL}/{theirs.id}").status_code == 404
    assert admin_client.get(URL).json()["count"] == 2
