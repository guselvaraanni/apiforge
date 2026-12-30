from django.urls import path

from apps.applications.views import ConsumerDetailView, ConsumerListView

urlpatterns = [
    path(
        "client-apps/<int:app_id>/consumers",
        ConsumerListView.as_view(),
        name="consumer-list",
    ),
    path(
        "consumers/<int:consumer_id>",
        ConsumerDetailView.as_view(),
        name="consumer-detail",
    ),
]
