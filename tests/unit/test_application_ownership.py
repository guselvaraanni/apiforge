from types import SimpleNamespace

from apps.applications.permissions import IsApplicationOwnerOrAdmin


def test_owner_can_access_own_application():
    user = SimpleNamespace(is_authenticated=True, is_admin_role=False, id=10)
    application = SimpleNamespace(owner_id=10)
    request = SimpleNamespace(user=user)

    assert IsApplicationOwnerOrAdmin().has_object_permission(request, None, application)


def test_developer_cannot_access_foreign_application():
    user = SimpleNamespace(is_authenticated=True, is_admin_role=False, id=10)
    application = SimpleNamespace(owner_id=99)
    request = SimpleNamespace(user=user)

    assert (
        IsApplicationOwnerOrAdmin().has_object_permission(request, None, application)
        is False
    )


def test_admin_can_access_any_application():
    user = SimpleNamespace(is_authenticated=True, is_admin_role=True, id=1)
    application = SimpleNamespace(owner_id=99)
    request = SimpleNamespace(user=user)

    assert IsApplicationOwnerOrAdmin().has_object_permission(request, None, application)
