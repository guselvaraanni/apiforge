from django.utils import timezone
from rest_framework import serializers

from apps.api_keys.models import APIKey


class APIKeyRegenerateSerializer(serializers.Serializer):
    expires_at = serializers.DateTimeField(required=False, allow_null=True)

    def validate_expires_at(self, value):
        if value is not None and value <= timezone.now():
            raise serializers.ValidationError("Expiration must be in the future.")
        return value


class APIKeyCreateSerializer(APIKeyRegenerateSerializer):
    name = serializers.CharField(max_length=120)

    def validate_name(self, value):
        name = value.strip()
        if not name:
            raise serializers.ValidationError("Key name is required.")
        return name


class APIKeySerializer(serializers.ModelSerializer):
    application_id = serializers.IntegerField(source="application.id", read_only=True)
    is_active = serializers.SerializerMethodField()

    class Meta:
        model = APIKey
        fields = (
            "id",
            "application_id",
            "name",
            "key_prefix",
            "expires_at",
            "revoked_at",
            "last_used_at",
            "created_at",
            "is_active",
        )
        read_only_fields = fields

    def get_is_active(self, obj) -> bool:
        return obj.is_usable


class APIKeyCreatedSerializer(APIKeySerializer):
    api_key = serializers.CharField(read_only=True)

    class Meta(APIKeySerializer.Meta):
        fields = APIKeySerializer.Meta.fields + ("api_key",)
