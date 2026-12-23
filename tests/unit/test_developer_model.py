import pytest
from django.contrib.auth import get_user_model

Developer = get_user_model()


@pytest.mark.django_db
def test_create_user_hashes_password_and_defaults_to_developer_role():
    user = Developer.objects.create_user(
        email="dev@example.com",
        password="StrongPass123!",
        full_name="Example Developer",
    )

    assert user.email == "dev@example.com"
    assert user.role == Developer.Role.DEVELOPER
    assert user.is_staff is False
    assert user.check_password("StrongPass123!")
    assert user.password != "StrongPass123!"


@pytest.mark.django_db
def test_create_superuser_uses_admin_role():
    admin = Developer.objects.create_superuser(
        email="admin@example.com",
        password="StrongPass123!",
    )

    assert admin.role == Developer.Role.ADMIN
    assert admin.is_staff is True
    assert admin.is_superuser is True
