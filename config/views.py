import logging

from django.db import connection
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

logger = logging.getLogger("apiforge")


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
