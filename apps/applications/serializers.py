from rest_framework import serializers

from apps.applications.models import Consumer


class ConsumerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Consumer
        fields = (
            "id",
            "client_app",
            "name",
            "email",
            "plan",
            "is_active",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "client_app", "created_at", "updated_at")

    def validate_plan(self, value):
        if value and value.client_app_id != self.context["client_app_id"]:
            raise serializers.ValidationError("This plan was not found.")
        return value

    def validate_email(self, value):
        email = value.lower()
        duplicates = Consumer.objects.filter(
            client_app_id=self.context["client_app_id"], email=email
        )
        if self.instance:
            duplicates = duplicates.exclude(pk=self.instance.pk)
        if duplicates.exists():
            raise serializers.ValidationError("A consumer with this email exists.")
        return email
