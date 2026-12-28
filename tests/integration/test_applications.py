import pytest

from apps.applications.models import DeveloperApplication
from apps.developers.models import Developer


@pytest.mark.django_db
def test_create_application_assigns_authenticated_owner(
    api_client, developer, developer_password, auth_header
):
    headers = auth_header(api_client, developer.email, developer_password)
    response = api_client.post(
        "/api/v1/applications",
        {
            "name": "Shopping Mobile App",
            "description": "Mobile client for catalog APIs",
        },
        format="json",
        **headers,
    )

    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "Shopping Mobile App"
    assert body["owner_id"] == developer.id
    assert body["status"] == "active"


@pytest.mark.django_db
def test_application_list_returns_only_owner_applications(
    api_client, developer, developer_password, auth_header
):
    other = Developer.objects.create_user(
        email="other@example.com",
        password=developer_password,
        full_name="Other Developer",
    )
    DeveloperApplication.objects.create(owner=developer, name="Mine")
    DeveloperApplication.objects.create(owner=other, name="Theirs")

    headers = auth_header(api_client, developer.email, developer_password)
    response = api_client.get("/api/v1/applications", **headers)

    assert response.status_code == 200
    names = [item["name"] for item in response.json()]
    assert names == ["Mine"]


@pytest.mark.django_db
def test_developer_cannot_read_another_developers_application(
    api_client, developer, developer_password, auth_header
):
    other = Developer.objects.create_user(
        email="other@example.com",
        password=developer_password,
        full_name="Other Developer",
    )
    foreign_app = DeveloperApplication.objects.create(owner=other, name="Secret App")

    headers = auth_header(api_client, developer.email, developer_password)
    response = api_client.get(f"/api/v1/applications/{foreign_app.id}", **headers)

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "permission_denied"


@pytest.mark.django_db
def test_admin_can_list_all_applications(
    api_client, developer, admin_user, developer_password, auth_header
):
    DeveloperApplication.objects.create(owner=developer, name="Dev App")
    headers = auth_header(api_client, admin_user.email, developer_password)

    response = api_client.get("/api/v1/applications", **headers)

    assert response.status_code == 200
    names = [item["name"] for item in response.json()]
    assert "Dev App" in names


@pytest.mark.django_db
def test_owner_can_update_and_deactivate_application(
    api_client, developer, developer_password, auth_header
):
    application = DeveloperApplication.objects.create(
        owner=developer,
        name="Shopping Mobile App",
        description="Old description",
    )
    headers = auth_header(api_client, developer.email, developer_password)

    update = api_client.put(
        f"/api/v1/applications/{application.id}",
        {
            "name": "Shopping Mobile App",
            "description": "Updated description",
            "status": "active",
        },
        format="json",
        **headers,
    )
    delete = api_client.delete(f"/api/v1/applications/{application.id}", **headers)

    application.refresh_from_db()
    assert update.status_code == 200
    assert update.json()["description"] == "Updated description"
    assert delete.status_code == 200
    assert delete.json()["status"] == "inactive"
    assert application.status == DeveloperApplication.Status.INACTIVE


@pytest.mark.django_db
def test_duplicate_application_name_is_rejected(
    api_client, developer, developer_password, auth_header
):
    DeveloperApplication.objects.create(owner=developer, name="Shopping Mobile App")
    headers = auth_header(api_client, developer.email, developer_password)

    response = api_client.post(
        "/api/v1/applications",
        {"name": "Shopping Mobile App", "description": "Duplicate"},
        format="json",
        **headers,
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "validation_error"


@pytest.mark.django_db
def test_application_endpoints_require_jwt(api_client):
    response = api_client.get("/api/v1/applications")
    assert response.status_code == 401
