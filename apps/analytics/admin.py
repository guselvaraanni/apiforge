from django.contrib import admin

from apps.analytics.models import AuditLog, ProcessStep, RequestLog


class ProcessStepInline(admin.TabularInline):
    model = ProcessStep
    extra = 0


@admin.register(RequestLog)
class RequestLogAdmin(admin.ModelAdmin):
    inlines = [ProcessStepInline]
    list_display = (
        "created_at", "client_app", "consumer", "end_user",
        "method", "path", "status", "duration_ms",
    )
    list_filter = ("client_app", "status", "method")
    search_fields = ("request_id", "path", "end_user", "error_code")


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "user", "client_app", "action", "target")
    list_filter = ("client_app", "action")
    search_fields = ("target", "user__email")
