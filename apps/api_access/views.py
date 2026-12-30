from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.analytics.audit import audit
from apps.api_access.serializers import AccessUpdateSerializer
from apps.api_access.services import allowed_services, set_access
from apps.applications.services import visible_consumers
from apps.client_apps.serializers import ServiceSerializer
from apps.developers.permissions import CanManageOrReadOnly
from config.openapi import error_responses


class ConsumerAccessView(APIView):
    permission_classes = [CanManageOrReadOnly]

    @extend_schema(
        summary="List the services a consumer can use",
        responses={200: ServiceSerializer(many=True), **error_responses(401, 404)},
    )
    def get(self, request, consumer_id):
        consumer = get_object_or_404(visible_consumers(request.user), pk=consumer_id)
        return Response(ServiceSerializer(allowed_services(consumer), many=True).data)

    @extend_schema(
        summary="Set the services a consumer can use",
        description="Replaces the whole list. Send an empty list to remove all access.",
        request=AccessUpdateSerializer,
        responses={
            200: ServiceSerializer(many=True),
            **error_responses(400, 401, 403, 404),
        },
    )
    def put(self, request, consumer_id):
        consumer = get_object_or_404(visible_consumers(request.user), pk=consumer_id)
        serializer = AccessUpdateSerializer(
            data=request.data, context={"consumer": consumer}
        )
        serializer.is_valid(raise_exception=True)
        services = serializer.validated_data["services"]
        set_access(consumer, services)
        names = ", ".join(service.prefix for service in services) or "none"
        audit(request.user, consumer.client_app, "access.updated", f"{consumer.name}: {names}")
        return Response(ServiceSerializer(allowed_services(consumer), many=True).data)
