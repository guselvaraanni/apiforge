from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from apps.developers.models import Developer


@admin.register(Developer)
class DeveloperAdmin(UserAdmin):
    ordering = ("email",)
    list_display = (
        "email", "full_name", "role", "client_app", "is_active", "is_staff", "date_joined",
    )
    list_filter = ("role", "client_app", "is_active", "is_staff")
    search_fields = ("email", "full_name")
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Profile", {"fields": ("full_name", "role", "client_app")}),
        (
            "Permissions",
            {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")},
        ),
        ("Timestamps", {"fields": ("last_login", "date_joined", "updated_at")}),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": (
                    "email", "full_name", "role", "client_app", "password1", "password2",
                ),
            },
        ),
    )
    readonly_fields = ("date_joined", "updated_at", "last_login")
    filter_horizontal = ("groups", "user_permissions")
