from rest_framework import serializers

from apps.api_access.models import ApplicationAPIAccess
from apps.api_registry.models import RegisteredAPI


class AccessRequestCreateSerializer(serializers.Serializer):
    api_id = serializers.IntegerField()

    def validate_api_id(self, value):
        try:
            registered_api = RegisteredAPI.objects.get(pk=value)
        except RegisteredAPI.DoesNotExist as exc:
            raise serializers.ValidationError("Registered API was not found.") from exc
        if not registered_api.is_active:
            raise serializers.ValidationError("This API is not available for access requests.")
        self.context["registered_api"] = registered_api
        return value


class ApplicationAPIAccessSerializer(serializers.ModelSerializer):
    application_id = serializers.IntegerField(source="application.id", read_only=True)
    application_name = serializers.CharField(source="application.name", read_only=True)
    api_id = serializers.IntegerField(source="registered_api.id", read_only=True)
    api_name = serializers.CharField(source="registered_api.name", read_only=True)
    api_slug = serializers.CharField(source="registered_api.slug", read_only=True)
    reviewed_by_email = serializers.EmailField(
        source="reviewed_by.email",
        read_only=True,
        allow_null=True,
    )

    class Meta:
        model = ApplicationAPIAccess
        fields = (
            "id",
            "application_id",
            "application_name",
            "api_id",
            "api_name",
            "api_slug",
            "status",
            "requested_at",
            "reviewed_at",
            "reviewed_by_email",
        )
        read_only_fields = fields
