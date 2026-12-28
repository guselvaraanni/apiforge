from django.contrib import admin
from django.urls import include, path

from config.views import health

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/health", health, name="health"),
    path("api/v1/", include("apps.developers.urls")),
    path("api/v1/", include("apps.applications.urls")),
    path("api/v1/", include("apps.api_registry.urls")),
    path("api/v1/", include("apps.api_access.urls")),
    path("api/v1/", include("apps.api_keys.urls")),
    path("api/v1/", include("apps.gateway.urls")),
    path("api/v1/", include("apps.analytics.urls")),
]
