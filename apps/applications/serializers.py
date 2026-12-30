from rest_framework import serializers

from apps.applications.models import Consumer


class ConsumerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Consumer
        fields = ("id", "client_app", "name", "email", "is_active", "created_at", "updated_at")
        read_only_fields = ("id", "client_app", "created_at", "updated_at")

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
