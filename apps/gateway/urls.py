from django.urls import path

from apps.gateway.views import ApplicationRateLimitView, GatewayDispatchView

urlpatterns = [
    path(
        "gateway/<slug:api_slug>",
        GatewayDispatchView.as_view(),
        name="gateway-dispatch",
    ),
    path(
        "applications/<int:application_id>/rate-limit",
        ApplicationRateLimitView.as_view(),
        name="application-rate-limit",
    ),
]
