from django.apps import AppConfig


class ClientAppsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.client_apps"
    label = "client_apps"
    verbose_name = "Client apps"
