"""Views for managing services and endpoints by hand."""

from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.analytics.audit import audit, save_update
from apps.client_apps.serializers import EndpointSerializer, ServiceSerializer
from apps.client_apps.services import (
    visible_client_apps,
    visible_endpoints,
    visible_services,
)
from apps.developers.permissions import CanManageOrReadOnly
from config.openapi import error_responses

READ_ERRORS = error_responses(401, 404)
WRITE_ERRORS = error_responses(400, 401, 403, 404)


class ServiceListView(APIView):
    permission_classes = [CanManageOrReadOnly]

    @extend_schema(
        summary="List a client app's services",
        responses={200: ServiceSerializer(many=True), **READ_ERRORS},
    )
    def get(self, request, app_id):
        app = get_object_or_404(visible_client_apps(request.user), pk=app_id)
        return Response(ServiceSerializer(app.services.all(), many=True).data)

    @extend_schema(
        summary="Add a service to a client app",
        request=ServiceSerializer,
        responses={201: ServiceSerializer, **WRITE_ERRORS},
    )
    def post(self, request, app_id):
        app = get_object_or_404(visible_client_apps(request.user), pk=app_id)
        serializer = ServiceSerializer(data=request.data, context={"client_app": app})
        serializer.is_valid(raise_exception=True)
        service = serializer.save(client_app=app)
        audit(request.user, app, "service.created", service.name)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class ServiceDetailView(APIView):
    permission_classes = [CanManageOrReadOnly]

    @extend_schema(
        summary="Show a service",
        responses={200: ServiceSerializer, **READ_ERRORS},
    )
    def get(self, request, service_id):
        service = get_object_or_404(visible_services(request.user), pk=service_id)
        return Response(ServiceSerializer(service).data)

    @extend_schema(
        summary="Rename, disable or enable a service",
        request=ServiceSerializer,
        responses={200: ServiceSerializer, **WRITE_ERRORS},
    )
    def patch(self, request, service_id):
        service = get_object_or_404(visible_services(request.user), pk=service_id)
        serializer = ServiceSerializer(service, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        save_update(request.user, serializer, "service", service.client_app)
        return Response(serializer.data)

    @extend_schema(
        summary="Delete a service and its endpoints",
        responses={204: None, **error_responses(401, 403, 404)},
    )
    def delete(self, request, service_id):
        service = get_object_or_404(visible_services(request.user), pk=service_id)
        service.delete()
        audit(request.user, service.client_app, "service.deleted", service.name)
        return Response(status=status.HTTP_204_NO_CONTENT)


class EndpointListView(APIView):
    permission_classes = [CanManageOrReadOnly]

    @extend_schema(
        summary="List a service's endpoints",
        responses={200: EndpointSerializer(many=True), **READ_ERRORS},
    )
    def get(self, request, service_id):
        service = get_object_or_404(visible_services(request.user), pk=service_id)
        return Response(EndpointSerializer(service.endpoints.all(), many=True).data)

    @extend_schema(
        summary="Add an endpoint by hand",
        request=EndpointSerializer,
        responses={201: EndpointSerializer, **WRITE_ERRORS},
    )
    def post(self, request, service_id):
        service = get_object_or_404(visible_services(request.user), pk=service_id)
        serializer = EndpointSerializer(data=request.data, context={"service": service})
        serializer.is_valid(raise_exception=True)
        endpoint = serializer.save(service=service)
        audit(request.user, service.client_app, "endpoint.created", endpoint)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class EndpointDetailView(APIView):
    permission_classes = [CanManageOrReadOnly]

    @extend_schema(
        summary="Show an endpoint",
        responses={200: EndpointSerializer, **READ_ERRORS},
    )
    def get(self, request, endpoint_id):
        endpoint = get_object_or_404(visible_endpoints(request.user), pk=endpoint_id)
        return Response(EndpointSerializer(endpoint).data)

    @extend_schema(
        summary="Edit an endpoint",
        request=EndpointSerializer,
        responses={200: EndpointSerializer, **WRITE_ERRORS},
    )
    def patch(self, request, endpoint_id):
        endpoint = get_object_or_404(visible_endpoints(request.user), pk=endpoint_id)
        serializer = EndpointSerializer(
            endpoint,
            data=request.data,
            partial=True,
            context={"service": endpoint.service},
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        audit(request.user, endpoint.service.client_app, "endpoint.updated", endpoint)
        return Response(serializer.data)

    @extend_schema(
        summary="Delete an endpoint",
        responses={204: None, **error_responses(401, 403, 404)},
    )
    def delete(self, request, endpoint_id):
        endpoint = get_object_or_404(visible_endpoints(request.user), pk=endpoint_id)
        endpoint.delete()
        audit(request.user, endpoint.service.client_app, "endpoint.deleted", endpoint)
        return Response(status=status.HTTP_204_NO_CONTENT)
