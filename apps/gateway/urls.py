from django.urls import path

from apps.gateway.views import GatewayDispatchView

urlpatterns = [
    path(
        "gateway/<slug:api_slug>",
        GatewayDispatchView.as_view(),
        name="gateway-dispatch",
    ),
]
