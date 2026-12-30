from rest_framework.permissions import BasePermission


def is_active_user(user):
    # DRF sets user to None when nobody is logged in.
    return bool(user and user.is_authenticated and user.is_active)


class IsAdminRole(BasePermission):
    message = "Administrator access is required."

    def has_permission(self, request, view):
        user = request.user
        return is_active_user(user) and getattr(user, "is_admin_role", False)


class IsDeveloperRole(BasePermission):
    message = "Developer access is required."

    def has_permission(self, request, view):
        user = request.user
        return is_active_user(user) and getattr(user, "role", None) == "developer"
