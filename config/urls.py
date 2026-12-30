from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from apps.gateway.proxy import gateway
from config.views import health
from dashboard.views import dashboard

urlpatterns = [
    path("", RedirectView.as_view(url="/dashboard/")),
    path("dashboard/", dashboard, name="dashboard"),
    path("dashboard/<path:path>", dashboard),
    path("admin/", admin.site.urls),
    path("api/v1/health", health, name="health"),
    path("api/v1/schema", SpectacularAPIView.as_view(), name="schema"),
    path("api/v1/docs", SpectacularSwaggerView.as_view(url_name="schema"), name="docs"),
    path("api/v1/", include("apps.developers.urls")),
    path("api/v1/", include("apps.client_apps.urls")),
    path("api/v1/", include("apps.applications.urls")),
    path("api/v1/", include("apps.api_access.urls")),
    path("api/v1/", include("apps.api_keys.urls")),
    path("api/v1/", include("apps.gateway.urls")),
    path("api/v1/", include("apps.analytics.urls")),
    path("gateway/<slug:slug>/<path:path>", gateway, name="gateway"),
    # Catches /gateway/<slug>/ so it gets a JSON error too.
    path("gateway/<slug:slug>/", gateway),
]
