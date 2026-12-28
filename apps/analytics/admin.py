from django.contrib import admin

from apps.analytics.models import APIUsageLog


@admin.register(APIUsageLog)
class APIUsageLogAdmin(admin.ModelAdmin):
    list_display = (
        "created_at",
        "application",
        "registered_api",
        "http_method",
        "request_path",
        "status_code",
        "duration_ms",
        "success",
        "error_code",
    )
    list_filter = ("success", "status_code", "http_method")
    search_fields = ("request_path", "error_code")
