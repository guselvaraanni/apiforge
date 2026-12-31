from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from apps.client_apps.models import ClientApp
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


class CreateUserSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)
    full_name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    client_app = serializers.PrimaryKeyRelatedField(
        queryset=ClientApp.objects.all(),
        required=False,
        help_text="Required for super admins. App admins can leave it out.",
    )

    def validate_email(self, value):
        email = value.lower()
        if Developer.objects.filter(email=email).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return email

    def validate(self, attrs):
        # Used only to reject passwords that look like the email or name.
        candidate = Developer(email=attrs["email"], full_name=attrs.get("full_name", ""))
        try:
            validate_password(attrs["password"], user=candidate)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"password": exc.messages}) from exc
        return attrs


class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField()


class LoginSerializer(serializers.Serializer):
    # A sample account can use a short name such as ForgeUser.
    email = serializers.CharField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate(self, attrs):
        attrs["user"] = login_user(
            self.context.get("request"), attrs["email"], attrs["password"]
        )
        return attrs
