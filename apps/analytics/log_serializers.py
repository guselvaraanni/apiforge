from rest_framework import serializers

from apps.analytics.models import AuditLog, ProcessStep, RequestLog


class RequestLogSerializer(serializers.ModelSerializer):
    client_app_name = serializers.CharField(source="client_app.name", default=None)
    consumer_name = serializers.CharField(source="consumer.name", default=None)
    endpoint_path = serializers.CharField(source="endpoint.path", default=None)

    class Meta:
        model = RequestLog
        fields = (
            "id",
            "request_id",
            "created_at",
            "client_app",
            "client_app_name",
            "consumer",
            "consumer_name",
            "endpoint",
            "endpoint_path",
            "end_user",
            "method",
            "path",
            "status",
            "duration_ms",
            "error_code",
        )


class ProcessStepSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProcessStep
        fields = ("step", "result", "detail")


class RequestLogDetailSerializer(RequestLogSerializer):
    api_key_name = serializers.CharField(source="api_key.name", default=None)
    steps = ProcessStepSerializer(many=True)

    class Meta(RequestLogSerializer.Meta):
        fields = RequestLogSerializer.Meta.fields + (
            "api_key_name",
            "response_preview",
            "steps",
        )


class RequestLogPageSerializer(serializers.Serializer):
    """Describes one page of logs in the OpenAPI schema."""

    count = serializers.IntegerField()
    page = serializers.IntegerField()
    pages = serializers.IntegerField()
    results = RequestLogSerializer(many=True)


class AuditLogSerializer(serializers.ModelSerializer):
    user_email = serializers.CharField(source="user.email", default=None)
    client_app_name = serializers.CharField(source="client_app.name", default=None)

    class Meta:
        model = AuditLog
        fields = (
            "id",
            "created_at",
            "user",
            "user_email",
            "client_app",
            "client_app_name",
            "action",
            "target",
        )


class AuditLogPageSerializer(serializers.Serializer):
    """Describes one page of audit logs in the OpenAPI schema."""

    count = serializers.IntegerField()
    page = serializers.IntegerField()
    pages = serializers.IntegerField()
    results = AuditLogSerializer(many=True)
