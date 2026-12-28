from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.api_access.exceptions import AccessWorkflowError
from apps.api_access.models import ApplicationAPIAccess
from apps.api_access.serializers import (
    AccessRequestCreateSerializer,
    ApplicationAPIAccessSerializer,
)
from apps.api_access.services import (
    approve_api_access,
    reject_api_access,
    request_api_access,
    revoke_api_access,
)
from apps.api_registry.models import RegisteredAPI
from apps.applications.models import DeveloperApplication
from apps.applications.permissions import IsApplicationOwnerOrAdmin
from apps.developers.permissions import IsAdminRole


def workflow_error_response(exc):
    http_status = status.HTTP_400_BAD_REQUEST
    if exc.code == "not_found":
        http_status = status.HTTP_404_NOT_FOUND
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


class AccessRequestCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, application_id):
        application, error = get_owned_application(request, application_id)
        if error:
            return error

        serializer = AccessRequestCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            access = request_api_access(
                application=application,
                registered_api=serializer.context["registered_api"],
            )
        except AccessWorkflowError as exc:
            return workflow_error_response(exc)

        return Response(
            ApplicationAPIAccessSerializer(access).data,
            status=status.HTTP_201_CREATED,
        )


class ApplicationPermissionListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, application_id):
        application, error = get_owned_application(request, application_id)
        if error:
            return error

        records = ApplicationAPIAccess.objects.select_related(
            "application",
            "registered_api",
            "reviewed_by",
        ).filter(application=application)
        return Response(ApplicationAPIAccessSerializer(records, many=True).data)


class AccessRequestQueueView(APIView):
    permission_classes = [IsAdminRole]

    def get(self, request):
        records = ApplicationAPIAccess.objects.select_related(
            "application",
            "registered_api",
            "reviewed_by",
        ).filter(status=ApplicationAPIAccess.Status.PENDING)
        return Response(ApplicationAPIAccessSerializer(records, many=True).data)


class AccessRequestApproveView(APIView):
    permission_classes = [IsAdminRole]

    def post(self, request, access_id):
        try:
            access = approve_api_access(access_id=access_id, reviewer=request.user)
        except AccessWorkflowError as exc:
            return workflow_error_response(exc)
        return Response(ApplicationAPIAccessSerializer(access).data)


class AccessRequestRejectView(APIView):
    permission_classes = [IsAdminRole]

    def post(self, request, access_id):
        try:
            access = reject_api_access(access_id=access_id, reviewer=request.user)
        except AccessWorkflowError as exc:
            return workflow_error_response(exc)
        return Response(ApplicationAPIAccessSerializer(access).data)


class ApplicationPermissionRevokeView(APIView):
    permission_classes = [IsAdminRole]

    def post(self, request, application_id, api_id):
        application = get_object_or_404(DeveloperApplication, pk=application_id)
        registered_api = get_object_or_404(RegisteredAPI, pk=api_id)
        try:
            access = revoke_api_access(
                application=application,
                registered_api=registered_api,
                reviewer=request.user,
            )
        except AccessWorkflowError as exc:
            return workflow_error_response(exc)
        return Response(ApplicationAPIAccessSerializer(access).data)
