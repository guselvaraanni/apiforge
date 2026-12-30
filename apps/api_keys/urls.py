from django.urls import path

from apps.api_keys.views import (
    APIKeyRegenerateView,
    APIKeyRevokeView,
    ConsumerAPIKeyListView,
)

urlpatterns = [
    path(
        "consumers/<int:consumer_id>/keys",
        ConsumerAPIKeyListView.as_view(),
        name="consumer-api-key-list",
    ),
    path(
        "keys/<int:key_id>/revoke",
        APIKeyRevokeView.as_view(),
        name="api-key-revoke",
    ),
    path(
        "keys/<int:key_id>/regenerate",
        APIKeyRegenerateView.as_view(),
        name="api-key-regenerate",
    ),
]
