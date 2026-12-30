import pytest
from django.core.cache import cache
from rest_framework.test import APIClient

from apps.api_access.models import ApplicationAPIAccess
from apps.api_keys.services import generate_api_key
from apps.api_registry.models import RegisteredAPI
from apps.applications.models import Consumer
from apps.client_apps.models import ClientApp
from apps.developers.models import Developer
from apps.developers.services import issue_token_pair

PASSWORD = "StrongPass123!"


def client_for(user):
    """Return a client that is logged in as this user."""
    client = APIClient()
    token = issue_token_pair(user)["access"]
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    return client


@pytest.fixture(autouse=True)
def reset_login_throttle():
    # Login attempts are counted in the cache.
    cache.clear()


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def password():
    return PASSWORD


@pytest.fixture
def developer():
    return Developer.objects.create_user(
        email="dev@example.com", password=PASSWORD, role=Developer.Role.APP_ADMIN
    )


@pytest.fixture
def other_developer():
    return Developer.objects.create_user(email="other@example.com")


@pytest.fixture
def admin_user():
    return Developer.objects.create_superuser(email="admin@example.com", password=PASSWORD)


@pytest.fixture
def dev_client(developer):
    return client_for(developer)


@pytest.fixture
def admin_client(admin_user):
    return client_for(admin_user)


@pytest.fixture
def application(developer):
    # Old v1 tests still call a consumer an "application".
    app = ClientApp.objects.create(name="ShopEasy", slug="shopeasy", target="shopeasy")
    developer.client_app = app
    developer.save()
    return Consumer.objects.create(client_app=app, name="Test", email="test@example.com")


@pytest.fixture
def products_api():
    return RegisteredAPI.objects.get(slug="products")


@pytest.fixture
def approved_app(application, products_api):
    ApplicationAPIAccess.objects.create(
        application=application,
        registered_api=products_api,
        status=ApplicationAPIAccess.Status.APPROVED,
    )
    return application


@pytest.fixture
def api_key(approved_app):
    """Return (key record, raw key)."""
    return generate_api_key(application=approved_app, name="Test key")
