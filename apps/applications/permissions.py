from rest_framework.permissions import BasePermission


class IsApplicationOwnerOrAdmin(BasePermission):
    message = "You do not have access to this application."

    def has_object_permission(self, request, view, obj):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if getattr(user, "is_super_admin", False):
            return True
        return obj.owner_id == user.id
