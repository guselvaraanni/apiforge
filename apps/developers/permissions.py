from rest_framework.permissions import SAFE_METHODS, BasePermission


def is_active_user(user):
    # DRF sets user to None when nobody is logged in.
    return bool(user and user.is_authenticated and user.is_active)


class IsSuperAdmin(BasePermission):
    message = "Super admin access is required."

    def has_permission(self, request, view):
        user = request.user
        return is_active_user(user) and user.is_super_admin


class IsAppAdmin(BasePermission):
    message = "App admin access is required."

    def has_permission(self, request, view):
        user = request.user
        return is_active_user(user) and user.is_app_admin


class IsAdmin(BasePermission):
    """Super admins and app admins."""

    message = "Admin access is required."

    def has_permission(self, request, view):
        user = request.user
        return is_active_user(user) and (user.is_super_admin or user.is_app_admin)


class IsSuperAdminOrReadOnly(BasePermission):
    """Every role can read. Only super admins can make changes."""

    message = "Super admin access is required."

    def has_permission(self, request, view):
        user = request.user
        if not is_active_user(user):
            return False
        return request.method in SAFE_METHODS or user.is_super_admin


class CanManageOrReadOnly(BasePermission):
    """Every role can read. Only admins can make changes."""

    message = "Viewers have read-only access."

    def has_permission(self, request, view):
        user = request.user
        if not is_active_user(user):
            return False
        if request.method in SAFE_METHODS:
            return True
        return user.is_super_admin or user.is_app_admin
