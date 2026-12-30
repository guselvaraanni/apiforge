import pytest
from django.core.management import call_command

from apps.developers.models import Developer

pytestmark = pytest.mark.django_db


def login(client, email, password):
    return client.post(
        "/api/v1/auth/login", {"email": email, "password": password}, format="json"
    )


def test_health_check(api_client):
    assert api_client.get("/api/v1/health").status_code == 200


def test_public_signup_is_off(api_client):
    assert api_client.post("/api/v1/auth/register", {}, format="json").status_code == 404


def test_create_superadmin_command(monkeypatch, password):
    monkeypatch.setattr(
        "apps.developers.management.commands.create_superadmin.getpass",
        lambda prompt: password,
    )
    call_command("create_superadmin", "Boss@Example.com")
    assert Developer.objects.get(email="boss@example.com").is_super_admin


def test_login_and_profile(api_client, developer, password):
    response = login(api_client, developer.email, password)
    assert response.status_code == 200

    token = response.json()["access"]
    profile = api_client.get("/api/v1/auth/profile", HTTP_AUTHORIZATION=f"Bearer {token}")
    assert profile.json()["email"] == developer.email


def test_wrong_password_is_rejected(api_client, developer):
    response = login(api_client, developer.email, "wrong-password")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "authentication_failed"


def test_disabled_user_cannot_login(api_client, developer, password):
    developer.is_active = False
    developer.save()
    assert login(api_client, developer.email, password).status_code == 401


def test_profile_needs_login(api_client):
    assert api_client.get("/api/v1/auth/profile").status_code == 401


def test_refresh_gives_new_token(api_client, developer, password):
    refresh = login(api_client, developer.email, password).json()["refresh"]
    response = api_client.post("/api/v1/auth/refresh", {"refresh": refresh}, format="json")
    assert response.json()["access"]


def test_logout_cancels_refresh_token(api_client, developer, password):
    body = {"refresh": login(api_client, developer.email, password).json()["refresh"]}

    assert api_client.post("/api/v1/auth/logout", body, format="json").status_code == 200
    assert api_client.post("/api/v1/auth/refresh", body, format="json").status_code == 401
    assert api_client.post("/api/v1/auth/logout", body, format="json").status_code == 400


