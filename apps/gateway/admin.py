from django.contrib import admin

from apps.gateway.models import Plan, UsageCounter


@admin.register(Plan)
class PlanAdmin(admin.ModelAdmin):
    list_display = ("name", "client_app", "requests_per_minute")
    list_filter = ("client_app",)


@admin.register(UsageCounter)
class UsageCounterAdmin(admin.ModelAdmin):
    list_display = ("key", "window_start", "count")
    search_fields = ("key",)
