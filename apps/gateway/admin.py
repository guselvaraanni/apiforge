from django.contrib import admin

from apps.gateway.models import Plan, RateLimit, UsageCounter


@admin.register(Plan)
class PlanAdmin(admin.ModelAdmin):
    list_display = ("name", "client_app", "requests_per_minute", "monthly_quota")
    list_filter = ("client_app",)


@admin.register(RateLimit)
class RateLimitAdmin(admin.ModelAdmin):
    list_display = ("service", "requests_per_minute")
    list_filter = ("service__client_app",)


@admin.register(UsageCounter)
class UsageCounterAdmin(admin.ModelAdmin):
    list_display = ("key", "window_start", "count")
    search_fields = ("key",)
