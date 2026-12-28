from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.applications.models import DeveloperApplication
from apps.applications.permissions import IsApplicationOwnerOrAdmin
from apps.applications.serializers import (
    ApplicationCreateSerializer,
    ApplicationSerializer,
    ApplicationUpdateSerializer,
)
from apps.applications.services import (
    create_application,
    deactivate_application,
    list_applications_for_user,
    update_application,
)


class ApplicationListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        applications = list_applications_for_user(request.user)
        return Response(ApplicationSerializer(applications, many=True).data)

    def post(self, request):
        serializer = ApplicationCreateSerializer(
            data=request.data,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        application = create_application(
            owner=request.user,
            name=serializer.validated_data["name"],
            description=serializer.validated_data.get("description", ""),
        )
        return Response(
            ApplicationSerializer(application).data,
            status=status.HTTP_201_CREATED,
        )


class ApplicationDetailView(APIView):
    permission_classes = [IsAuthenticated, IsApplicationOwnerOrAdmin]

    def get_application(self, request, application_id):
        application = get_object_or_404(
            DeveloperApplication.objects.select_related("owner"),
            pk=application_id,
        )
        self.check_object_permissions(request, application)
        return application

    def get(self, request, application_id):
        application = self.get_application(request, application_id)
        return Response(ApplicationSerializer(application).data)

    def put(self, request, application_id):
        application = self.get_application(request, application_id)
        serializer = ApplicationUpdateSerializer(
            application,
            data=request.data,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        application = update_application(
            application,
            name=serializer.validated_data["name"],
            description=serializer.validated_data.get("description", ""),
            status=serializer.validated_data.get("status", application.status),
        )
        return Response(ApplicationSerializer(application).data)

    def delete(self, request, application_id):
        application = self.get_application(request, application_id)
        application = deactivate_application(application)
        return Response(ApplicationSerializer(application).data)
