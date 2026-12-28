from rest_framework import serializers

from apps.applications.models import DeveloperApplication


class ApplicationSerializer(serializers.ModelSerializer):
    owner_id = serializers.IntegerField(source="owner.id", read_only=True)
    owner_email = serializers.EmailField(source="owner.email", read_only=True)

    class Meta:
        model = DeveloperApplication
        fields = (
            "id",
            "name",
            "description",
            "status",
            "owner_id",
            "owner_email",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "owner_id",
            "owner_email",
            "created_at",
            "updated_at",
        )

    def validate_name(self, value):
        name = value.strip()
        if not name:
            raise serializers.ValidationError("Application name is required.")
        return name


class ApplicationCreateSerializer(ApplicationSerializer):
    class Meta(ApplicationSerializer.Meta):
        read_only_fields = ApplicationSerializer.Meta.read_only_fields + ("status",)

    def validate_name(self, value):
        name = super().validate_name(value)
        owner = self.context["request"].user
        if DeveloperApplication.objects.filter(owner=owner, name__iexact=name).exists():
            raise serializers.ValidationError(
                "You already have an application with this name."
            )
        return name


class ApplicationUpdateSerializer(ApplicationSerializer):
    def validate_name(self, value):
        name = super().validate_name(value)
        application = self.instance
        exists = (
            DeveloperApplication.objects.filter(owner=application.owner, name__iexact=name)
            .exclude(pk=application.pk)
            .exists()
        )
        if exists:
            raise serializers.ValidationError(
                "You already have an application with this name."
            )
        return name
