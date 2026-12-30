from rest_framework import serializers

from apps.developers.models import Developer
from apps.developers.services import login_user


class DeveloperProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = Developer
        fields = (
            "id",
            "email",
            "full_name",
            "role",
            "client_app",
            "is_active",
            "date_joined",
        )
        read_only_fields = fields


class LoginResponseSerializer(serializers.Serializer):
    """Describes the login response in the OpenAPI schema."""

    access = serializers.CharField()
    refresh = serializers.CharField()
    token_type = serializers.CharField()
    user = DeveloperProfileSerializer()


class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField()


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate(self, attrs):
        attrs["user"] = login_user(
            self.context.get("request"), attrs["email"], attrs["password"]
        )
        return attrs
