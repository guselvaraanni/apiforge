from django.urls import path

from apps.client_apps.catalog_views import (
    EndpointDetailView,
    EndpointListView,
    ServiceDetailView,
    ServiceListView,
)
from apps.client_apps.views import (
    ClientAppDetailView,
    ClientAppImportView,
    ClientAppListView,
)

urlpatterns = [
    path("client-apps", ClientAppListView.as_view(), name="client-app-list"),
    path(
        "client-apps/<int:app_id>",
        ClientAppDetailView.as_view(),
        name="client-app-detail",
    ),
    path(
        "client-apps/<int:app_id>/import",
        ClientAppImportView.as_view(),
        name="client-app-import",
    ),
    path(
        "client-apps/<int:app_id>/services",
        ServiceListView.as_view(),
        name="service-list",
    ),
    path("services/<int:service_id>", ServiceDetailView.as_view(), name="service-detail"),
    path(
        "services/<int:service_id>/endpoints",
        EndpointListView.as_view(),
        name="endpoint-list",
    ),
    path(
        "endpoints/<int:endpoint_id>",
        EndpointDetailView.as_view(),
        name="endpoint-detail",
    ),
]
