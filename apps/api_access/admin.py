from django.contrib import admin

from apps.api_access.models import ApplicationAPIAccess


@admin.register(ApplicationAPIAccess)
class ApplicationAPIAccessAdmin(admin.ModelAdmin):
    list_display = (
        "application",
        "registered_api",
        "status",
        "requested_at",
        "reviewed_by",
    )
    list_filter = ("status",)
    search_fields = ("application__name", "registered_api__slug")
