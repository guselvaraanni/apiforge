from django.contrib import admin

from apps.client_apps.models import ClientApp, Endpoint, Service


@admin.register(ClientApp)
class ClientAppAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "target", "is_active", "created_at")
    list_filter = ("is_active", "target")
    search_fields = ("name", "slug")


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ("name", "prefix", "client_app", "is_active")
    list_filter = ("client_app", "is_active")


@admin.register(Endpoint)
class EndpointAdmin(admin.ModelAdmin):
    list_display = ("method", "path", "service", "source", "is_removed")
    list_filter = ("source", "method", "is_removed")
    search_fields = ("path",)
