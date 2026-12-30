import logging

from django.contrib.auth import authenticate
from django.db import IntegrityError, transaction
from rest_framework.exceptions import AuthenticationFailed, ValidationError
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from apps.developers.models import Developer

logger = logging.getLogger("apiforge")


def register_developer(*, email, password, full_name):
    try:
        with transaction.atomic():
            developer = Developer.objects.create_user(
                email=email,
                password=password,
                full_name=full_name,
                role=Developer.Role.VIEWER,
            )
    except IntegrityError as exc:
        # Two simultaneous requests can both pass the serializer's email check.
        raise ValidationError(
            {"email": ["An account with this email already exists."]}
        ) from exc
    logger.info("Developer registered id=%s", developer.id)
    return developer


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
