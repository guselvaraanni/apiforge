from rest_framework.permissions import SAFE_METHODS, BasePermission

from apps.developers.permissions import IsAdminRole


class IsAdminOrReadOnly(BasePermission):
    message = "Administrator access is required to modify registered APIs."

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return bool(request.user and request.user.is_authenticated)
        return IsAdminRole().has_permission(request, view)
