from rest_framework import serializers

from apps.client_apps.models import ClientApp


class ClientAppSerializer(serializers.ModelSerializer):
    class Meta:
        model = ClientApp
        fields = (
            "id",
            "name",
            "slug",
            "target",
            "openapi_url",
            "is_active",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "created_at", "updated_at")

    def validate_slug(self, value):
        # Consumers call /gateway/<slug>/, so changing it would break them.
        if self.instance and value != self.instance.slug:
            raise serializers.ValidationError("The slug can't be changed.")
        return value

    def validate_openapi_url(self, value):
        if value not in ("", "/openapi.json"):
            raise serializers.ValidationError("Use /openapi.json or leave this blank.")
        return value
