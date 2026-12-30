from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.analytics.audit import audit, save_update
from apps.applications.serializers import ConsumerSerializer
from apps.applications.services import visible_consumers
from apps.client_apps.services import visible_client_apps
from apps.developers.permissions import CanManageOrReadOnly
from config.openapi import error_responses


class ConsumerListView(APIView):
    permission_classes = [CanManageOrReadOnly]

    @extend_schema(
        summary="List a client app's consumers",
        responses={200: ConsumerSerializer(many=True), **error_responses(401, 404)},
    )
    def get(self, request, app_id):
        app = get_object_or_404(visible_client_apps(request.user), pk=app_id)
        return Response(ConsumerSerializer(app.consumers.all(), many=True).data)

    @extend_schema(
        summary="Add a consumer to a client app",
        request=ConsumerSerializer,
        responses={201: ConsumerSerializer, **error_responses(400, 401, 403, 404)},
    )
    def post(self, request, app_id):
        app = get_object_or_404(visible_client_apps(request.user), pk=app_id)
        serializer = ConsumerSerializer(
            data=request.data, context={"client_app_id": app.id}
        )
        serializer.is_valid(raise_exception=True)
        consumer = serializer.save(client_app=app)
        audit(request.user, app, "consumer.created", consumer.name)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class ConsumerDetailView(APIView):
    permission_classes = [CanManageOrReadOnly]

    @extend_schema(
        summary="Show a consumer",
        responses={200: ConsumerSerializer, **error_responses(401, 404)},
    )
    def get(self, request, consumer_id):
        consumer = get_object_or_404(visible_consumers(request.user), pk=consumer_id)
        return Response(ConsumerSerializer(consumer).data)

    @extend_schema(
        summary="Edit, disable or enable a consumer",
        description='Send {"is_active": false} to block the consumer\'s API keys.',
        request=ConsumerSerializer,
        responses={200: ConsumerSerializer, **error_responses(400, 401, 403, 404)},
    )
    def patch(self, request, consumer_id):
        consumer = get_object_or_404(visible_consumers(request.user), pk=consumer_id)
        serializer = ConsumerSerializer(
            consumer,
            data=request.data,
            partial=True,
            context={"client_app_id": consumer.client_app_id},
        )
        serializer.is_valid(raise_exception=True)
        save_update(request.user, serializer, "consumer", consumer.client_app)
        return Response(serializer.data)
