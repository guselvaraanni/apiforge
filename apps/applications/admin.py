from django.contrib import admin

from apps.applications.models import Consumer


@admin.register(Consumer)
class ConsumerAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "client_app", "plan", "is_active", "created_at")
    list_filter = ("client_app", "is_active")
    search_fields = ("name", "email")
