from django.contrib import admin

from apps.api_keys.models import APIKey


@admin.register(APIKey)
class APIKeyAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "consumer",
        "key_prefix",
        "expires_at",
        "revoked_at",
        "created_at",
    )
    list_filter = ("revoked_at",)
    search_fields = ("name", "key_prefix", "consumer__name")
    readonly_fields = (
        "consumer",
        "name",
        "key_prefix",
        "expires_at",
        "revoked_at",
        "last_used_at",
        "created_at",
    )
    exclude = ("key_hash",)
