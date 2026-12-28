from django.contrib import admin

from apps.gateway.models import APIRequestCounter, RateLimitConfiguration


@admin.register(RateLimitConfiguration)
class RateLimitConfigurationAdmin(admin.ModelAdmin):
    list_display = (
        "application",
        "requests_per_minute",
        "requests_per_hour",
        "is_enabled",
        "updated_at",
    )
    list_filter = ("is_enabled",)


@admin.register(APIRequestCounter)
class APIRequestCounterAdmin(admin.ModelAdmin):
    list_display = ("application", "window_type", "window_start", "request_count")
    list_filter = ("window_type",)
