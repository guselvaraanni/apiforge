import pytest
from rest_framework.test import APIClient


@pytest.fixture
def api_client():
    return APIClient()


@pytest.mark.django_db
def test_health_returns_ok_when_database_is_available(api_client):
    response = api_client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "apiforge",
        "database": "up",
    }


@pytest.mark.django_db
def test_health_rejects_non_get_methods(api_client):
    response = api_client.post("/api/v1/health", {}, format="json")

    assert response.status_code == 405
