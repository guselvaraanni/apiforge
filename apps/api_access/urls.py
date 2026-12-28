from django.urls import path

from apps.api_access.views import (
    AccessRequestApproveView,
    AccessRequestCreateView,
    AccessRequestQueueView,
    AccessRequestRejectView,
    ApplicationPermissionListView,
    ApplicationPermissionRevokeView,
)

urlpatterns = [
    path(
        "applications/<int:application_id>/access-requests",
        AccessRequestCreateView.as_view(),
        name="access-request-create",
    ),
    path(
        "applications/<int:application_id>/permissions",
        ApplicationPermissionListView.as_view(),
        name="application-permission-list",
    ),
    path(
        "applications/<int:application_id>/permissions/<int:api_id>/revoke",
        ApplicationPermissionRevokeView.as_view(),
        name="application-permission-revoke",
    ),
    path("access-requests", AccessRequestQueueView.as_view(), name="access-request-queue"),
    path(
        "access-requests/<int:access_id>/approve",
        AccessRequestApproveView.as_view(),
        name="access-request-approve",
    ),
    path(
        "access-requests/<int:access_id>/reject",
        AccessRequestRejectView.as_view(),
        name="access-request-reject",
    ),
]
