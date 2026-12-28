from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from rest_framework.exceptions import AuthenticationFailed

from apps.developers.models import Developer


class DeveloperProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = Developer
        fields = (
            "id",
            "email",
            "full_name",
            "role",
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


class RegisterSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8, trim_whitespace=False)
    full_name = serializers.CharField(max_length=150)

    def validate_email(self, value):
        email = Developer.objects.normalize_email(value).lower()
        if Developer.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return email

    def validate(self, attrs):
        if "role" in self.initial_data:
            raise serializers.ValidationError(
                {"role": "Role cannot be set during registration."}
            )
        # The similarity check needs the other fields, so it runs here rather
        # than in validate_password. This Developer instance is never saved.
        candidate = Developer(email=attrs["email"], full_name=attrs["full_name"])
        try:
            validate_password(attrs["password"], user=candidate)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"password": list(exc.messages)}) from exc
        return attrs


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate(self, attrs):
        email = attrs["email"].lower()
        password = attrs["password"]
        user = authenticate(
            request=self.context.get("request"),
            username=email,
            password=password,
        )
        if user is None or not user.is_active:
            raise AuthenticationFailed("Invalid email or password.")
        attrs["user"] = user
        return attrs
