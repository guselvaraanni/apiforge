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


class APIKeySerializer(serializers.ModelSerializer):
    consumer_id = serializers.IntegerField(read_only=True)
    status = serializers.ChoiceField(choices=["active", "expired", "revoked"])

    class Meta:
        model = APIKey
        fields = (
            "id",
            "consumer_id",
            "name",
            "key_prefix",
            "status",
            "expires_at",
            "revoked_at",
            "last_used_at",
            "created_at",
        )
        read_only_fields = fields


class APIKeyCreatedSerializer(APIKeySerializer):
    api_key = serializers.CharField(read_only=True)

    class Meta(APIKeySerializer.Meta):
        fields = APIKeySerializer.Meta.fields + ("api_key",)
