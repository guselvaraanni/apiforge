from django.urls import path

from apps.api_access.views import ConsumerAccessView

urlpatterns = [
    path(
        "consumers/<int:consumer_id>/access",
        ConsumerAccessView.as_view(),
        name="consumer-access",
    ),
]
