from rest_framework import serializers

from apps.client_apps.models import ClientApp, Endpoint, Service
from apps.client_apps.services import normalize_path, path_prefix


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


class SyncResultSerializer(serializers.Serializer):
    """Describes the sync response in the OpenAPI schema."""

    services_added = serializers.IntegerField()
    endpoints_added = serializers.IntegerField()
    endpoints_removed = serializers.IntegerField()
    endpoints_restored = serializers.IntegerField()


class ServiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Service
        fields = ("id", "client_app", "name", "prefix", "is_active", "created_at")
        read_only_fields = ("id", "client_app", "created_at")

    def validate_prefix(self, value):
        if self.instance:
            # Existing endpoint paths start with this prefix.
            if value != self.instance.prefix:
                raise serializers.ValidationError("The prefix can't be changed.")
        elif Service.objects.filter(
            client_app=self.context["client_app"], prefix=value
        ).exists():
            raise serializers.ValidationError("A service with this prefix exists.")
        return value


class EndpointSerializer(serializers.ModelSerializer):
    class Meta:
        model = Endpoint
        fields = (
            "id",
            "service",
            "method",
            "path",
            "summary",
            "source",
            "is_removed",
            "created_at",
        )
        read_only_fields = ("id", "service", "source", "is_removed", "created_at")

    def validate(self, attrs):
        service = self.context["service"]
        method = attrs.get("method") or self.instance.method
        path = attrs.get("path") or self.instance.path

        if "path" in attrs:
            path = attrs["path"] = normalize_path(path)
            if path_prefix(path) != service.prefix:
                raise serializers.ValidationError(
                    {"path": [f"The path must start with /{service.prefix}."]}
                )

        duplicates = Endpoint.objects.filter(service=service, method=method, path=path)
        if self.instance:
            duplicates = duplicates.exclude(pk=self.instance.pk)
        if duplicates.exists():
            raise serializers.ValidationError({"path": ["This endpoint already exists."]})
        return attrs
