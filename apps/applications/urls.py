from django.urls import path

from apps.applications.views import ApplicationDetailView, ApplicationListCreateView

urlpatterns = [
    path("applications", ApplicationListCreateView.as_view(), name="application-list"),
    path(
        "applications/<int:application_id>",
        ApplicationDetailView.as_view(),
        name="application-detail",
    ),
]
