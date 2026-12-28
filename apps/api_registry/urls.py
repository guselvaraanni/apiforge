from django.urls import path

from apps.api_registry.views import RegisteredAPIDetailView, RegisteredAPIListCreateView

urlpatterns = [
    path("apis", RegisteredAPIListCreateView.as_view(), name="registered-api-list"),
    path("apis/<int:api_id>", RegisteredAPIDetailView.as_view(), name="registered-api-detail"),
]
