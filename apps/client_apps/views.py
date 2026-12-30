from django.db import transaction
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.analytics.audit import audit, save_update
from apps.client_apps.importer import sync_endpoints
from apps.client_apps.serializers import ClientAppSerializer, SyncResultSerializer
from apps.client_apps.services import visible_client_apps
from apps.developers.permissions import CanManageOrReadOnly, IsSuperAdminOrReadOnly
from config.openapi import error_responses


class ClientAppListView(APIView):
    permission_classes = [IsSuperAdminOrReadOnly]

    @extend_schema(
        summary="List client apps (super admins see all, others see their own)",
        responses={200: ClientAppSerializer(many=True), **error_responses(401)},
    )
    def get(self, request):
        apps = visible_client_apps(request.user)
        return Response(ClientAppSerializer(apps, many=True).data)

    @extend_schema(
        summary="Create a client app",
        description="If openapi_url is set, its services and endpoints are imported.",
        request=ClientAppSerializer,
        responses={201: ClientAppSerializer, **error_responses(400, 401, 403)},
    )
    def post(self, request):
        serializer = ClientAppSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        # If the import fails, the app isn't saved either.
        with transaction.atomic():
            app = serializer.save()
            if app.openapi_url:
                sync_endpoints(app)
            audit(request.user, app, "client_app.created", app.name)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class ClientAppDetailView(APIView):
    permission_classes = [IsSuperAdminOrReadOnly]

    @extend_schema(
        summary="Show a client app",
        responses={200: ClientAppSerializer, **error_responses(401, 404)},
    )
    def get(self, request, app_id):
        app = get_object_or_404(visible_client_apps(request.user), pk=app_id)
        return Response(ClientAppSerializer(app).data)

    @extend_schema(
        summary="Edit, disable or enable a client app",
        description='Send {"is_active": false} to disable the app.',
        request=ClientAppSerializer,
        responses={200: ClientAppSerializer, **error_responses(400, 401, 403, 404)},
    )
    def patch(self, request, app_id):
        app = get_object_or_404(visible_client_apps(request.user), pk=app_id)
        serializer = ClientAppSerializer(app, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        save_update(request.user, serializer, "client_app", app)
        return Response(serializer.data)


class ClientAppSyncView(APIView):
    permission_classes = [CanManageOrReadOnly]

    @extend_schema(
        summary="Sync services and endpoints with the OpenAPI file",
        description="Adds new endpoints and marks imported ones that are gone.",
        request=None,
        responses={200: SyncResultSerializer, **error_responses(400, 401, 403, 404)},
    )
    def post(self, request, app_id):
        app = get_object_or_404(visible_client_apps(request.user), pk=app_id)
        result = sync_endpoints(app)
        audit(request.user, app, "client_app.synced", app.name)
        return Response(result)
