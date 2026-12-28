"""Shared pieces for the OpenAPI documentation. They do not affect behaviour."""

from rest_framework import serializers


class ErrorDetailSerializer(serializers.Serializer):
    code = serializers.CharField()
    message = serializers.CharField()
    details = serializers.JSONField(required=False)


class ErrorResponseSerializer(serializers.Serializer):
    error = ErrorDetailSerializer()


def error_responses(*status_codes):
    return {code: ErrorResponseSerializer for code in status_codes}
