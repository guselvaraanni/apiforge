from django.urls import path

from apps.client_apps.views import ClientAppDetailView, ClientAppListView

urlpatterns = [
    path("client-apps", ClientAppListView.as_view(), name="client-app-list"),
    path(
        "client-apps/<int:app_id>",
        ClientAppDetailView.as_view(),
        name="client-app-detail",
    ),
]
