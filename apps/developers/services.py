import logging

from django.contrib.auth import authenticate
from rest_framework.exceptions import (
    AuthenticationFailed,
    PermissionDenied,
    ValidationError,
)
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from apps.developers.models import Developer

logger = logging.getLogger("apiforge")


def login_user(request, email, password):
    """Return the user for these credentials, or raise an error."""
    # authenticate() also returns None for disabled accounts.
    user = authenticate(request=request, username=email.lower(), password=password)
    if user is None:
        raise AuthenticationFailed("Invalid email or password.")
    return user


def issue_token_pair(user):
    refresh = RefreshToken.for_user(user)
    logger.info("JWT issued for developer id=%s role=%s", user.id, user.role)
    return {
        "access": str(refresh.access_token),
        "refresh": str(refresh),
        "token_type": "Bearer",
    }


def logout_user(refresh_token):
    """Blacklist the refresh token so it can't be used again."""
    try:
        RefreshToken(refresh_token).blacklist()
    except TokenError as exc:
        raise ValidationError({"refresh": ["Token is invalid or expired."]}) from exc


def visible_users(user):
    """Super admins see everyone. App admins see users of their own app."""
    if user.is_super_admin:
        return Developer.objects.all()
    if user.client_app_id is None:
        return Developer.objects.none()
    return Developer.objects.filter(client_app_id=user.client_app_id)


def create_user(creator, email, password, full_name="", client_app=None):
    """Super admins create app admins. App admins create viewers."""
    # The role comes from the creator, so nobody can pick a higher one.
    if creator.is_super_admin:
        if client_app is None:
            raise ValidationError({"client_app": ["This field is required."]})
        role = Developer.Role.APP_ADMIN
    elif creator.is_app_admin and creator.client_app_id:
        if client_app and client_app.id != creator.client_app_id:
            raise PermissionDenied("You can only add users to your own app.")
        client_app = creator.client_app
        role = Developer.Role.VIEWER
    else:
        raise PermissionDenied("You can't create users.")

    user = Developer.objects.create_user(
        email=email,
        password=password,
        full_name=full_name,
        role=role,
        client_app=client_app,
    )
    logger.info("User created id=%s role=%s by=%s", user.id, role, creator.id)
    return user
