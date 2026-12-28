from django.apps import AppConfig


class ApiRegistryConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.api_registry"
    label = "api_registry"
    verbose_name = "API Registry"
