from rest_framework import serializers

from apps.gateway.models import Plan, RateLimit


class PlanSerializer(serializers.ModelSerializer):
    class Meta:
        model = Plan
        fields = (
            "id",
            "client_app",
            "name",
            "requests_per_minute",
            "monthly_quota",
            "created_at",
        )
        read_only_fields = ("id", "client_app", "created_at")

    def validate_name(self, value):
        duplicates = Plan.objects.filter(
            client_app_id=self.context["client_app_id"], name=value
        )
        if self.instance:
            duplicates = duplicates.exclude(pk=self.instance.pk)
        if duplicates.exists():
            raise serializers.ValidationError("A plan with this name exists.")
        return value


class RateLimitSerializer(serializers.ModelSerializer):
    class Meta:
        model = RateLimit
        fields = ("service", "requests_per_minute")
        read_only_fields = ("service",)


class UsageSerializer(serializers.Serializer):
    """Describes the usage response in the OpenAPI schema."""

    requests_per_minute = serializers.IntegerField()
    monthly_quota = serializers.IntegerField(allow_null=True)
    used_this_month = serializers.IntegerField()
