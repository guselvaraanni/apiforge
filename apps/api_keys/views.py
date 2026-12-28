from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.api_keys.exceptions import APIKeyError
from apps.api_keys.models import APIKey
from apps.api_keys.serializers import (
    APIKeyCreateSerializer,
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
    permission_classes = [IsAuthenticated]

    def get(self, request, application_id):
        application, error = get_owned_application(request, application_id)
        if error:
            return error
        keys = list_application_keys(application)
        return Response(APIKeySerializer(keys, many=True).data)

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
    permission_classes = [IsAuthenticated]

    def delete(self, request, key_id):
        api_key, error = get_owned_key(request, key_id)
        if error:
            return error
        api_key = revoke_api_key(api_key)
        return Response(APIKeySerializer(api_key).data)


class APIKeyRegenerateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, key_id):
        api_key, error = get_owned_key(request, key_id)
        if error:
            return error

        expires_at = api_key.expires_at
        if "expires_at" in request.data:
            serializer = APIKeyCreateSerializer(
                data={"name": api_key.name, "expires_at": request.data.get("expires_at")}
            )
            serializer.is_valid(raise_exception=True)
            expires_at = serializer.validated_data.get("expires_at")
        try:
            api_key, raw_key = regenerate_api_key(
                api_key,
                expires_at=expires_at,
            )
        except APIKeyError as exc:
            return api_key_error_response(exc)

        payload = APIKeySerializer(api_key).data
        payload["api_key"] = raw_key
        return Response(payload)
