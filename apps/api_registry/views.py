from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.api_registry.models import RegisteredAPI
from apps.api_registry.permissions import IsAdminOrReadOnly
from apps.api_registry.serializers import RegisteredAPISerializer


class RegisteredAPIListCreateView(APIView):
    permission_classes = [IsAdminOrReadOnly]

    def get(self, request):
        apis = RegisteredAPI.objects.all()
        return Response(RegisteredAPISerializer(apis, many=True).data)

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

    def get(self, request, api_id):
        registered_api = self.get_object(api_id)
        return Response(RegisteredAPISerializer(registered_api).data)

    def put(self, request, api_id):
        registered_api = self.get_object(api_id)
        serializer = RegisteredAPISerializer(registered_api, data=request.data)
        serializer.is_valid(raise_exception=True)
        registered_api = serializer.save()
        return Response(RegisteredAPISerializer(registered_api).data)
