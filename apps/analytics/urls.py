from django.urls import path

from apps.analytics.log_views import (
    AuditLogListView,
    RequestLogDetailView,
    RequestLogListView,
)
from apps.analytics.views import AnalyticsOverviewView

urlpatterns = [
    path("analytics/overview", AnalyticsOverviewView.as_view(), name="analytics-overview"),
    path("logs", RequestLogListView.as_view(), name="log-list"),
    path("logs/<int:log_id>", RequestLogDetailView.as_view(), name="log-detail"),
    path("audit-logs", AuditLogListView.as_view(), name="audit-log-list"),
]
