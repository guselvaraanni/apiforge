from django.contrib import admin

from apps.api_access.models import ServiceAccess


@admin.register(ServiceAccess)
class ServiceAccessAdmin(admin.ModelAdmin):
    list_display = ("consumer", "service", "created_at")
    list_filter = ("service__client_app",)
