from drf_spectacular.utils import extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.analytics.log_filters import read_filters
from apps.analytics.serializers import AnalyticsSerializer, SummaryFilterSerializer
from apps.analytics.summary import build_summary
from config.openapi import error_responses


class AnalyticsOverviewView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="Summary numbers and chart data for the dashboard",
        description=(
            "Super admins see all client apps. Grouped lists show the 10 busiest. "
            "counts ignore the time range."
        ),
        parameters=[SummaryFilterSerializer],
        responses={200: AnalyticsSerializer, **error_responses(400, 401)},
    )
    def get(self, request):
        filters = read_filters(request, SummaryFilterSerializer)
        return Response(build_summary(request.user, **filters))
