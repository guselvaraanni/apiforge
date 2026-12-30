"""Response shapes for the OpenAPI schema. The data is built in services.py."""

from rest_framework import serializers


class ConsumerRequestCountSerializer(serializers.Serializer):
    consumer_id = serializers.IntegerField()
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
    requests_per_consumer = ConsumerRequestCountSerializer(many=True)
    usage_over_time = DailyRequestCountSerializer(many=True)
