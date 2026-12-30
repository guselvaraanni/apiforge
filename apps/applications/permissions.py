from rest_framework.permissions import BasePermission


class IsApplicationOwnerOrAdmin(BasePermission):
    """Temporary check used by the old v1 views until they are replaced."""

    message = "You do not have access to this consumer."

    def has_object_permission(self, request, view, obj):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        return user.is_super_admin or obj.client_app_id == user.client_app_id
