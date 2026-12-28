import pytest

from apps.api_access.models import ApplicationAPIAccess
from apps.api_access.services import application_has_approved_access
from apps.api_registry.models import RegisteredAPI
from apps.applications.models import DeveloperApplication
from apps.developers.models import Developer


@pytest.fixture
def application(developer):
    return DeveloperApplication.objects.create(
        owner=developer,
        name="Shopping Mobile App",
        description="Mobile client",
    )


@pytest.fixture
def products_api():
    return RegisteredAPI.objects.get(slug="products")


@pytest.mark.django_db
def test_owner_can_request_api_access(
    api_client, developer, developer_password, auth_header, application, products_api
):
    headers = auth_header(api_client, developer.email, developer_password)
    response = api_client.post(
        f"/api/v1/applications/{application.id}/access-requests",
        {"api_id": products_api.id},
        format="json",
        **headers,
    )

    assert response.status_code == 201
    assert response.json()["status"] == "pending"
    assert response.json()["api_slug"] == "products"


@pytest.mark.django_db
def test_developer_cannot_request_access_for_foreign_application(
    api_client, developer, developer_password, auth_header, products_api
):
    other = Developer.objects.create_user(
        email="other@example.com",
        password=developer_password,
        full_name="Other Developer",
    )
    foreign_app = DeveloperApplication.objects.create(owner=other, name="Other App")
    headers = auth_header(api_client, developer.email, developer_password)

    response = api_client.post(
        f"/api/v1/applications/{foreign_app.id}/access-requests",
        {"api_id": products_api.id},
        format="json",
        **headers,
    )

    assert response.status_code == 403
    assert ApplicationAPIAccess.objects.count() == 0


@pytest.mark.django_db
def test_admin_can_approve_access_and_permission_becomes_active(
    api_client,
    developer,
    admin_user,
    developer_password,
    auth_header,
    application,
    products_api,
):
    owner_headers = auth_header(api_client, developer.email, developer_password)
    create = api_client.post(
        f"/api/v1/applications/{application.id}/access-requests",
        {"api_id": products_api.id},
        format="json",
        **owner_headers,
    )
    access_id = create.json()["id"]

    admin_headers = auth_header(api_client, admin_user.email, developer_password)
    queue = api_client.get("/api/v1/access-requests", **admin_headers)
    approve = api_client.post(
        f"/api/v1/access-requests/{access_id}/approve",
        {},
        format="json",
        **admin_headers,
    )
    permissions = api_client.get(
        f"/api/v1/applications/{application.id}/permissions",
        **owner_headers,
    )

    application.refresh_from_db()
    products_api.refresh_from_db()
    assert queue.status_code == 200
    assert len(queue.json()) == 1
    assert approve.status_code == 200
    assert approve.json()["status"] == "approved"
    assert permissions.json()[0]["status"] == "approved"
    assert application_has_approved_access(application, products_api) is True


@pytest.mark.django_db
def test_developer_cannot_approve_access_request(
    api_client, developer, developer_password, auth_header, application, products_api
):
    headers = auth_header(api_client, developer.email, developer_password)
    create = api_client.post(
        f"/api/v1/applications/{application.id}/access-requests",
        {"api_id": products_api.id},
        format="json",
        **headers,
    )

    response = api_client.post(
        f"/api/v1/access-requests/{create.json()['id']}/approve",
        {},
        format="json",
        **headers,
    )

    assert response.status_code == 403


@pytest.mark.django_db
def test_admin_can_reject_and_owner_can_request_again(
    api_client,
    developer,
    admin_user,
    developer_password,
    auth_header,
    application,
    products_api,
):
    owner_headers = auth_header(api_client, developer.email, developer_password)
    admin_headers = auth_header(api_client, admin_user.email, developer_password)
    create = api_client.post(
        f"/api/v1/applications/{application.id}/access-requests",
        {"api_id": products_api.id},
        format="json",
        **owner_headers,
    )
    reject = api_client.post(
        f"/api/v1/access-requests/{create.json()['id']}/reject",
        {},
        format="json",
        **admin_headers,
    )
    retry = api_client.post(
        f"/api/v1/applications/{application.id}/access-requests",
        {"api_id": products_api.id},
        format="json",
        **owner_headers,
    )

    assert reject.status_code == 200
    assert reject.json()["status"] == "rejected"
    assert retry.status_code == 201
    assert retry.json()["status"] == "pending"
    assert application_has_approved_access(application, products_api) is False


@pytest.mark.django_db
def test_admin_can_revoke_approved_access(
    api_client,
    developer,
    admin_user,
    developer_password,
    auth_header,
    application,
    products_api,
):
    owner_headers = auth_header(api_client, developer.email, developer_password)
    admin_headers = auth_header(api_client, admin_user.email, developer_password)
    create = api_client.post(
        f"/api/v1/applications/{application.id}/access-requests",
        {"api_id": products_api.id},
        format="json",
        **owner_headers,
    )
    api_client.post(
        f"/api/v1/access-requests/{create.json()['id']}/approve",
        {},
        format="json",
        **admin_headers,
    )
    revoke = api_client.post(
        f"/api/v1/applications/{application.id}/permissions/{products_api.id}/revoke",
        {},
        format="json",
        **admin_headers,
    )

    application.refresh_from_db()
    products_api.refresh_from_db()
    assert revoke.status_code == 200
    assert revoke.json()["status"] == "revoked"
    assert application_has_approved_access(application, products_api) is False


@pytest.mark.django_db
def test_duplicate_pending_request_is_rejected(
    api_client, developer, developer_password, auth_header, application, products_api
):
    headers = auth_header(api_client, developer.email, developer_password)
    first = api_client.post(
        f"/api/v1/applications/{application.id}/access-requests",
        {"api_id": products_api.id},
        format="json",
        **headers,
    )
    second = api_client.post(
        f"/api/v1/applications/{application.id}/access-requests",
        {"api_id": products_api.id},
        format="json",
        **headers,
    )

    assert first.status_code == 201
    assert second.status_code == 400
    assert second.json()["error"]["code"] == "access_request_pending"


@pytest.mark.django_db
def test_inactive_application_cannot_request_access(
    api_client, developer, developer_password, auth_header, application, products_api
):
    application.status = DeveloperApplication.Status.INACTIVE
    application.save(update_fields=["status"])
    headers = auth_header(api_client, developer.email, developer_password)

    response = api_client.post(
        f"/api/v1/applications/{application.id}/access-requests",
        {"api_id": products_api.id},
        format="json",
        **headers,
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "application_inactive"
