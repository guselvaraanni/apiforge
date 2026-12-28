import logging

from django.db import IntegrityError, transaction
from rest_framework.exceptions import ValidationError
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
                role=Developer.Role.DEVELOPER,
            )
    except IntegrityError as exc:
        # Two simultaneous requests can both pass the serializer's email check.
        raise ValidationError(
            {"email": ["An account with this email already exists."]}
        ) from exc
    logger.info("Developer registered id=%s", developer.id)
    return developer


def issue_token_pair(user):
    refresh = RefreshToken.for_user(user)
    logger.info("JWT issued for developer id=%s role=%s", user.id, user.role)
    return {
        "access": str(refresh.access_token),
        "refresh": str(refresh),
        "token_type": "Bearer",
    }
