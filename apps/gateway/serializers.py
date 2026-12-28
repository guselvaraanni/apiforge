from rest_framework import serializers

from apps.gateway.models import RateLimitConfiguration


class GatewayResponseSerializer(serializers.Serializer):
    """Describes a successful gateway response in the OpenAPI schema."""

    api = serializers.CharField()
    application_id = serializers.IntegerField()
    data = serializers.ListField(child=serializers.DictField())


class RateLimitConfigurationSerializer(serializers.ModelSerializer):
    application_id = serializers.IntegerField(source="application.id", read_only=True)

    class Meta:
        model = RateLimitConfiguration
        fields = (
            "application_id",
            "requests_per_minute",
            "requests_per_hour",
            "is_enabled",
            "updated_at",
        )
        read_only_fields = ("application_id", "updated_at")

    def validate(self, attrs):
        minute = attrs.get(
            "requests_per_minute",
            getattr(self.instance, "requests_per_minute", 100),
        )
        hour = attrs.get(
            "requests_per_hour",
            getattr(self.instance, "requests_per_hour", 1000),
        )
        if minute < 1 or hour < 1:
            raise serializers.ValidationError("Rate limits must be at least 1.")
        if minute > hour:
            raise serializers.ValidationError(
                "requests_per_minute cannot exceed requests_per_hour."
            )
        return attrs
