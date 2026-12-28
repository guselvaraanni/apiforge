from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.api_registry.models import RegisteredAPI
from apps.api_registry.permissions import IsAdminOrReadOnly
from apps.api_registry.serializers import RegisteredAPISerializer
from config.openapi import error_responses


class RegisteredAPIListCreateView(APIView):
    permission_classes = [IsAdminOrReadOnly]

    @extend_schema(
        summary="List registered APIs",
        responses={200: RegisteredAPISerializer(many=True), **error_responses(401)},
    )
    def get(self, request):
        apis = RegisteredAPI.objects.all()
        return Response(RegisteredAPISerializer(apis, many=True).data)

    @extend_schema(
        summary="Register an API (administrator)",
        request=RegisteredAPISerializer,
        responses={201: RegisteredAPISerializer, **error_responses(400, 401, 403)},
    )
    def post(self, request):
        serializer = RegisteredAPISerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        registered_api = serializer.save()
        return Response(
            RegisteredAPISerializer(registered_api).data,
            status=status.HTTP_201_CREATED,
        )


class RegisteredAPIDetailView(APIView):
    permission_classes = [IsAdminOrReadOnly]

    def get_object(self, api_id):
        return get_object_or_404(RegisteredAPI, pk=api_id)

    @extend_schema(
        summary="Show a registered API",
        responses={200: RegisteredAPISerializer, **error_responses(401, 404)},
    )
    def get(self, request, api_id):
        registered_api = self.get_object(api_id)
        return Response(RegisteredAPISerializer(registered_api).data)

    @extend_schema(
        summary="Update a registered API (administrator)",
        request=RegisteredAPISerializer,
        responses={200: RegisteredAPISerializer, **error_responses(400, 401, 403, 404)},
    )
    def put(self, request, api_id):
        registered_api = self.get_object(api_id)
        serializer = RegisteredAPISerializer(registered_api, data=request.data)
        serializer.is_valid(raise_exception=True)
        registered_api = serializer.save()
        return Response(RegisteredAPISerializer(registered_api).data)
