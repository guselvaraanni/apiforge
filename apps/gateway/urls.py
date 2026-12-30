from django.urls import path

from apps.gateway.views import (
    ConsumerUsageView,
    PlanDetailView,
    PlanListView,
    ServiceRateLimitView,
)

urlpatterns = [
    path("client-apps/<int:app_id>/plans", PlanListView.as_view(), name="plan-list"),
    path("plans/<int:plan_id>", PlanDetailView.as_view(), name="plan-detail"),
    path(
        "services/<int:service_id>/rate-limit",
        ServiceRateLimitView.as_view(),
        name="service-rate-limit",
    ),
    path(
        "consumers/<int:consumer_id>/usage",
        ConsumerUsageView.as_view(),
        name="consumer-usage",
    ),
]
