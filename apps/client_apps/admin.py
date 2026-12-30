from django.contrib import admin

from apps.client_apps.models import ClientApp


@admin.register(ClientApp)
class ClientAppAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "target", "is_active", "created_at")
    list_filter = ("is_active", "target")
    search_fields = ("name", "slug")
