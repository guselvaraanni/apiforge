from django.urls import path

from apps.api_keys.views import (
    APIKeyRegenerateView,
    APIKeyRevokeView,
    ApplicationAPIKeyListCreateView,
)

urlpatterns = [
    path(
        "applications/<int:application_id>/keys",
        ApplicationAPIKeyListCreateView.as_view(),
        name="application-api-key-list",
    ),
    path("keys/<int:key_id>", APIKeyRevokeView.as_view(), name="api-key-revoke"),
    path(
        "keys/<int:key_id>/regenerate",
        APIKeyRegenerateView.as_view(),
        name="api-key-regenerate",
    ),
]
