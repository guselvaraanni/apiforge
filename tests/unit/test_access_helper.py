import pytest

from apps.api_access.models import ApplicationAPIAccess
from apps.api_access.services import application_has_approved_access
from apps.api_registry.models import RegisteredAPI
from apps.applications.models import DeveloperApplication


@pytest.mark.django_db
def test_pending_access_does_not_grant_permission(developer):
    application = DeveloperApplication.objects.create(owner=developer, name="App")
    products_api = RegisteredAPI.objects.get(slug="products")
    ApplicationAPIAccess.objects.create(
        application=application,
        registered_api=products_api,
        status=ApplicationAPIAccess.Status.PENDING,
    )

    assert application_has_approved_access(application, products_api) is False


@pytest.mark.django_db
def test_approved_access_grants_permission(developer):
    application = DeveloperApplication.objects.create(owner=developer, name="App")
    products_api = RegisteredAPI.objects.get(slug="products")
    ApplicationAPIAccess.objects.create(
        application=application,
        registered_api=products_api,
        status=ApplicationAPIAccess.Status.APPROVED,
    )

    assert application_has_approved_access(application, products_api) is True
