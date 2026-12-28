import logging

from django.db import connection
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

logger = logging.getLogger("apiforge")


health_response = inline_serializer(
    "HealthResponse",
    {
        "status": serializers.CharField(),
        "service": serializers.CharField(),
        "database": serializers.CharField(),
    },
)


@extend_schema(
    summary="Check the service and its database",
    auth=[],
    responses={200: health_response, 503: health_response},
)
@api_view(["GET"])
@permission_classes([AllowAny])
def health(request):
    database_status = "up"
    try:
        connection.ensure_connection()
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except Exception:
        database_status = "down"
        logger.exception("Health check could not reach the database")

    healthy = database_status == "up"
    payload = {
        "status": "ok" if healthy else "degraded",
        "service": "apiforge",
        "database": database_status,
    }
    return Response(payload, status=200 if healthy else 503)
