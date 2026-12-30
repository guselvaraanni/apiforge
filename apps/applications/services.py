from apps.applications.models import Consumer
from apps.client_apps.services import visible_client_apps


def visible_consumers(user):
    return Consumer.objects.filter(client_app__in=visible_client_apps(user))
