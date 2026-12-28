from types import SimpleNamespace

from apps.developers.permissions import IsAdminRole, IsDeveloperRole


def _request(user):
    return SimpleNamespace(user=user)


def test_admin_permission_allows_admin_role():
    user = SimpleNamespace(is_authenticated=True, is_active=True, is_admin_role=True)
    assert IsAdminRole().has_permission(_request(user), view=None) is True


def test_admin_permission_rejects_developer_role():
    user = SimpleNamespace(is_authenticated=True, is_active=True, is_admin_role=False)
    assert IsAdminRole().has_permission(_request(user), view=None) is False


def test_developer_permission_allows_developer_role():
    user = SimpleNamespace(is_authenticated=True, is_active=True, role="developer")
    assert IsDeveloperRole().has_permission(_request(user), view=None) is True
