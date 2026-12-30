from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.api_keys.exceptions import APIKeyError
from apps.api_keys.models import APIKey
from apps.api_keys.serializers import (
    APIKeyCreatedSerializer,
    APIKeyCreateSerializer,
    APIKeyRegenerateSerializer,
    APIKeySerializer,
)
from apps.api_keys.services import (
    generate_api_key,
    list_application_keys,
    regenerate_api_key,
    revoke_api_key,
)
from apps.applications.models import DeveloperApplication
from apps.applications.permissions import IsApplicationOwnerOrAdmin
from apps.developers.permissions import CanManageOrReadOnly
from config.openapi import error_responses


def api_key_error_response(exc):
    http_status = status.HTTP_400_BAD_REQUEST
    if exc.code in {"invalid_api_key", "api_key_revoked", "api_key_expired"}:
        http_status = status.HTTP_401_UNAUTHORIZED
    return Response(
        {"error": {"code": exc.code, "message": exc.message}},
        status=http_status,
    )


def get_owned_application(request, application_id):
    application = get_object_or_404(
        DeveloperApplication.objects.select_related("owner"),
        pk=application_id,
    )
    permission = IsApplicationOwnerOrAdmin()
    if not permission.has_object_permission(request, None, application):
        return None, Response(
            {
                "error": {
                    "code": "permission_denied",
                    "message": permission.message,
                }
            },
            status=status.HTTP_403_FORBIDDEN,
        )
    return application, None


def get_owned_key(request, key_id):
    api_key = get_object_or_404(
        APIKey.objects.select_related("application", "application__owner"),
        pk=key_id,
    )
    permission = IsApplicationOwnerOrAdmin()
    if not permission.has_object_permission(request, None, api_key.application):
        return None, Response(
            {
                "error": {
                    "code": "permission_denied",
                    "message": permission.message,
                }
            },
            status=status.HTTP_403_FORBIDDEN,
        )
    return api_key, None


class ApplicationAPIKeyListCreateView(APIView):
    permission_classes = [CanManageOrReadOnly]

    @extend_schema(
        summary="List an application's API keys",
        description="Returns metadata only. The full key and its hash are never included.",
        responses={200: APIKeySerializer(many=True), **error_responses(401, 403, 404)},
    )
    def get(self, request, application_id):
        application, error = get_owned_application(request, application_id)
        if error:
            return error
        keys = list_application_keys(application)
        return Response(APIKeySerializer(keys, many=True).data)

    @extend_schema(
        summary="Generate an API key",
        description="The full key is returned only in this response.",
        request=APIKeyCreateSerializer,
        responses={201: APIKeyCreatedSerializer, **error_responses(400, 401, 403, 404)},
    )
    def post(self, request, application_id):
        application, error = get_owned_application(request, application_id)
        if error:
            return error

        serializer = APIKeyCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            api_key, raw_key = generate_api_key(
                application=application,
                name=serializer.validated_data["name"],
                expires_at=serializer.validated_data.get("expires_at"),
            )
        except APIKeyError as exc:
            return api_key_error_response(exc)

        payload = APIKeySerializer(api_key).data
        payload["api_key"] = raw_key
        return Response(payload, status=status.HTTP_201_CREATED)


class APIKeyRevokeView(APIView):
    permission_classes = [CanManageOrReadOnly]

    @extend_schema(
        summary="Revoke an API key",
        responses={200: APIKeySerializer, **error_responses(401, 403, 404)},
    )
    def delete(self, request, key_id):
        api_key, error = get_owned_key(request, key_id)
        if error:
            return error
        api_key = revoke_api_key(api_key)
        return Response(APIKeySerializer(api_key).data)


class APIKeyRegenerateView(APIView):
    permission_classes = [CanManageOrReadOnly]

    @extend_schema(
        summary="Replace an API key",
        description=(
            "The old key stops working immediately. Omit expires_at to keep the "
            "current expiration, or send null to remove it."
        ),
        request=APIKeyRegenerateSerializer,
        responses={200: APIKeyCreatedSerializer, **error_responses(400, 401, 403, 404)},
    )
    def post(self, request, key_id):
        api_key, error = get_owned_key(request, key_id)
        if error:
            return error

        serializer = APIKeyRegenerateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            # expires_at is passed only when the client sent it.
            api_key, raw_key = regenerate_api_key(api_key, **serializer.validated_data)
        except APIKeyError as exc:
            return api_key_error_response(exc)

        payload = APIKeySerializer(api_key).data
        payload["api_key"] = raw_key
        return Response(payload)
