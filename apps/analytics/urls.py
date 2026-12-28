from django.urls import path

from apps.analytics.views import (
    AnalyticsOverviewView,
    APIAnalyticsView,
    ApplicationAnalyticsView,
)

urlpatterns = [
    path("analytics/overview", AnalyticsOverviewView.as_view(), name="analytics-overview"),
    path(
        "analytics/applications/<int:application_id>",
        ApplicationAnalyticsView.as_view(),
        name="analytics-application",
    ),
    path(
        "analytics/apis/<int:api_id>",
        APIAnalyticsView.as_view(),
        name="analytics-api",
    ),
]
