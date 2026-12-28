import pytest
from django.contrib.auth import get_user_model

Developer = get_user_model()


@pytest.mark.django_db
def test_register_creates_developer_and_hides_password(api_client):
    response = api_client.post(
        "/api/v1/auth/register",
        {
            "email": "newdev@example.com",
            "password": "StrongPass123!",
            "full_name": "New Developer",
        },
        format="json",
    )

    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "newdev@example.com"
    assert body["full_name"] == "New Developer"
    assert body["role"] == "developer"
    assert "password" not in body

    user = Developer.objects.get(email="newdev@example.com")
    assert user.check_password("StrongPass123!")
    assert user.role == Developer.Role.DEVELOPER


@pytest.mark.django_db
def test_register_rejects_duplicate_email(api_client, developer):
    response = api_client.post(
        "/api/v1/auth/register",
        {
            "email": developer.email,
            "password": "StrongPass123!",
            "full_name": "Duplicate",
        },
        format="json",
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "validation_error"


@pytest.mark.django_db
def test_register_rejects_admin_role_assignment(api_client):
    response = api_client.post(
        "/api/v1/auth/register",
        {
            "email": "sneaky@example.com",
            "password": "StrongPass123!",
            "full_name": "Sneaky",
            "role": "admin",
        },
        format="json",
    )

    assert response.status_code == 400
    assert Developer.objects.filter(email="sneaky@example.com").exists() is False


@pytest.mark.django_db
def test_login_returns_jwt_pair_and_profile(api_client, developer, developer_password):
    response = api_client.post(
        "/api/v1/auth/login",
        {"email": developer.email, "password": developer_password},
        format="json",
    )

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "Bearer"
    assert body["access"]
    assert body["refresh"]
    assert body["user"]["email"] == developer.email
    assert "password" not in body["user"]


@pytest.mark.django_db
def test_login_rejects_invalid_password_with_generic_error(
    api_client, developer
):
    response = api_client.post(
        "/api/v1/auth/login",
        {"email": developer.email, "password": "WrongPassword123!"},
        format="json",
    )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "authentication_failed"
    assert response.json()["error"]["message"] == "Invalid email or password."


@pytest.mark.django_db
def test_profile_requires_jwt(api_client):
    response = api_client.get("/api/v1/auth/profile")

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "not_authenticated"


@pytest.mark.django_db
def test_profile_returns_authenticated_developer(
    api_client, developer, developer_password, auth_header
):
    headers = auth_header(api_client, developer.email, developer_password)
    response = api_client.get("/api/v1/auth/profile", **headers)

    assert response.status_code == 200
    assert response.json()["email"] == developer.email
    assert response.json()["role"] == "developer"


@pytest.mark.django_db
def test_refresh_returns_new_access_token(api_client, developer, developer_password):
    login = api_client.post(
        "/api/v1/auth/login",
        {"email": developer.email, "password": developer_password},
        format="json",
    )
    refresh = login.json()["refresh"]

    response = api_client.post(
        "/api/v1/auth/refresh",
        {"refresh": refresh},
        format="json",
    )

    assert response.status_code == 200
    assert response.json()["access"]


@pytest.mark.django_db
def test_developer_cannot_pass_admin_check(
    api_client, developer, developer_password, auth_header
):
    headers = auth_header(api_client, developer.email, developer_password)
    response = api_client.get("/api/v1/auth/admin-check", **headers)

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "permission_denied"


@pytest.mark.django_db
def test_admin_can_pass_admin_check(
    api_client, admin_user, developer_password, auth_header
):
    headers = auth_header(api_client, admin_user.email, developer_password)
    response = api_client.get("/api/v1/auth/admin-check", **headers)

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


@pytest.mark.django_db
def test_inactive_user_cannot_login(api_client, developer, developer_password):
    developer.is_active = False
    developer.save(update_fields=["is_active"])

    response = api_client.post(
        "/api/v1/auth/login",
        {"email": developer.email, "password": developer_password},
        format="json",
    )

    assert response.status_code == 401
    assert response.json()["error"]["message"] == "Invalid email or password."
