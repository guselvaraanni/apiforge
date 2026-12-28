import pytest
from django.core.cache import cache
from rest_framework.test import APIClient

from apps.developers.models import Developer


@pytest.fixture(autouse=True)
def reset_login_throttle():
    """Login attempts are counted in the cache, which outlives a single test."""
    cache.clear()


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def developer_password():
    return "StrongPass123!"


@pytest.fixture
def developer(developer_password):
    return Developer.objects.create_user(
        email="dev@example.com",
        password=developer_password,
        full_name="Example Developer",
    )


@pytest.fixture
def admin_user(developer_password):
    return Developer.objects.create_superuser(
        email="admin@example.com",
        password=developer_password,
        full_name="Example Admin",
    )


@pytest.fixture
def auth_header():
    def _auth_header(api_client, email, password):
        response = api_client.post(
            "/api/v1/auth/login",
            {"email": email, "password": password},
            format="json",
        )
        token = response.json()["access"]
        return {"HTTP_AUTHORIZATION": f"Bearer {token}"}

    return _auth_header
