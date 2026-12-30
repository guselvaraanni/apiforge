"""Filters for the overview, and response shapes for the OpenAPI schema."""

from datetime import timedelta

from django.utils import timezone
from rest_framework import serializers

DEFAULT_DAYS = 7
# The daily chart has one point per day, so the range needs a limit.
MAX_DAYS = 366


class SummaryFilterSerializer(serializers.Serializer):
    client_app = serializers.IntegerField(required=False)
    start = serializers.DateTimeField(
        required=False, help_text="Default: 7 days before end."
    )
    end = serializers.DateTimeField(required=False, help_text="Default: now.")

    def validate(self, data):
        data.setdefault("end", timezone.now())
        if "start" not in data:
            data["start"] = data["end"] - timedelta(days=DEFAULT_DAYS)
        if data["start"] > data["end"]:
            raise serializers.ValidationError(
                "start must be earlier than or equal to end."
            )
        if data["end"] - data["start"] > timedelta(days=MAX_DAYS):
            raise serializers.ValidationError(
                f"Choose a range of at most {MAX_DAYS} days."
            )
        return data


class RecordCountsSerializer(serializers.Serializer):
    client_apps = serializers.IntegerField()
    services = serializers.IntegerField()
    endpoints = serializers.IntegerField()
    consumers = serializers.IntegerField()
    active_api_keys = serializers.IntegerField()


class RequestCountSerializer(serializers.Serializer):
    request_count = serializers.IntegerField()
    failed_requests = serializers.IntegerField()


class ClientAppRequestCountSerializer(RequestCountSerializer):
    client_app_id = serializers.IntegerField()
    name = serializers.CharField()


class ConsumerRequestCountSerializer(RequestCountSerializer):
    consumer_id = serializers.IntegerField()
    name = serializers.CharField()
    client_app_name = serializers.CharField(allow_null=True)


class ServiceRequestCountSerializer(RequestCountSerializer):
    service_id = serializers.IntegerField()
    name = serializers.CharField()
    client_app_name = serializers.CharField(allow_null=True)


class EndpointRequestCountSerializer(RequestCountSerializer):
    endpoint_id = serializers.IntegerField()
    method = serializers.CharField()
    path = serializers.CharField()
    client_app_name = serializers.CharField(allow_null=True)


class StatusRequestCountSerializer(serializers.Serializer):
    status = serializers.IntegerField()
    request_count = serializers.IntegerField()


class DailyRequestCountSerializer(RequestCountSerializer):
    day = serializers.DateField()


class AnalyticsSerializer(serializers.Serializer):
    start = serializers.DateTimeField()
    end = serializers.DateTimeField()
    counts = RecordCountsSerializer()
    total_requests = serializers.IntegerField()
    successful_requests = serializers.IntegerField()
    failed_requests = serializers.IntegerField()
    rate_limited_requests = serializers.IntegerField()
    error_rate = serializers.FloatField(help_text="Failed requests as a percentage.")
    avg_duration_ms = serializers.IntegerField()
    requests_per_client_app = ClientAppRequestCountSerializer(many=True)
    requests_per_consumer = ConsumerRequestCountSerializer(many=True)
    requests_per_service = ServiceRequestCountSerializer(many=True)
    requests_per_endpoint = EndpointRequestCountSerializer(many=True)
    requests_per_status = StatusRequestCountSerializer(many=True)
    usage_over_time = DailyRequestCountSerializer(many=True)
