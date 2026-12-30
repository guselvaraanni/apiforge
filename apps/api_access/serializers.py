from rest_framework import serializers

from apps.client_apps.models import Service


class AccessUpdateSerializer(serializers.Serializer):
    services = serializers.ListField(
        child=serializers.IntegerField(), help_text="IDs of all allowed services."
    )

    def validate_services(self, ids):
        ids = set(ids)
        # Only services of the consumer's own client app are allowed.
        consumer = self.context["consumer"]
        services = list(
            Service.objects.filter(client_app_id=consumer.client_app_id, id__in=ids)
        )
        if len(services) != len(ids):
            raise serializers.ValidationError("One or more services were not found.")
        return services
