"""Response shapes for the OpenAPI schema. The data is built in services.py."""

from rest_framework import serializers


class APIRequestCountSerializer(serializers.Serializer):
    api_id = serializers.IntegerField()
    slug = serializers.CharField()
    name = serializers.CharField()
    request_count = serializers.IntegerField()


class ApplicationRequestCountSerializer(serializers.Serializer):
    application_id = serializers.IntegerField()
    name = serializers.CharField()
    request_count = serializers.IntegerField()


class DailyRequestCountSerializer(serializers.Serializer):
    day = serializers.DateField()
    request_count = serializers.IntegerField()


class AnalyticsSerializer(serializers.Serializer):
    start = serializers.DateTimeField()
    end = serializers.DateTimeField()
    total_requests = serializers.IntegerField()
    successful_requests = serializers.IntegerField()
    failed_requests = serializers.IntegerField()
    requests_per_api = APIRequestCountSerializer(many=True)
    requests_per_application = ApplicationRequestCountSerializer(many=True)
    usage_over_time = DailyRequestCountSerializer(many=True)
    most_used_apis = APIRequestCountSerializer(many=True)


class ApplicationAnalyticsSerializer(AnalyticsSerializer):
    application_id = serializers.IntegerField()
    application_name = serializers.CharField()


class APIAnalyticsSerializer(AnalyticsSerializer):
    api_id = serializers.IntegerField()
    api_slug = serializers.CharField()
