"""Views for managing plans and limits."""

from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.analytics.audit import audit
from apps.applications.services import visible_consumers
from apps.client_apps.services import visible_client_apps, visible_services
from apps.developers.permissions import CanManageOrReadOnly
from apps.gateway.limits import usage_summary
from apps.gateway.models import Plan, RateLimit
from apps.gateway.serializers import PlanSerializer, RateLimitSerializer, UsageSerializer
from config.openapi import error_responses

READ_ERRORS = error_responses(401, 404)
WRITE_ERRORS = error_responses(400, 401, 403, 404)
DELETE_ERRORS = error_responses(401, 403, 404)


def get_plan(request, plan_id):
    plans = Plan.objects.filter(client_app__in=visible_client_apps(request.user))
    return get_object_or_404(plans, pk=plan_id)


class PlanListView(APIView):
    permission_classes = [CanManageOrReadOnly]

    @extend_schema(
        summary="List a client app's plans",
        responses={200: PlanSerializer(many=True), **READ_ERRORS},
    )
    def get(self, request, app_id):
        app = get_object_or_404(visible_client_apps(request.user), pk=app_id)
        return Response(PlanSerializer(app.plans.all(), many=True).data)

    @extend_schema(
        summary="Create a plan",
        request=PlanSerializer,
        responses={201: PlanSerializer, **WRITE_ERRORS},
    )
    def post(self, request, app_id):
        app = get_object_or_404(visible_client_apps(request.user), pk=app_id)
        serializer = PlanSerializer(data=request.data, context={"client_app_id": app.id})
        serializer.is_valid(raise_exception=True)
        plan = serializer.save(client_app=app)
        audit(request.user, app, "plan.created", plan.name)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class PlanDetailView(APIView):
    permission_classes = [CanManageOrReadOnly]

    @extend_schema(summary="Show a plan", responses={200: PlanSerializer, **READ_ERRORS})
    def get(self, request, plan_id):
        return Response(PlanSerializer(get_plan(request, plan_id)).data)

    @extend_schema(
        summary="Edit a plan",
        request=PlanSerializer,
        responses={200: PlanSerializer, **WRITE_ERRORS},
    )
    def patch(self, request, plan_id):
        plan = get_plan(request, plan_id)
        serializer = PlanSerializer(
            plan,
            data=request.data,
            partial=True,
            context={"client_app_id": plan.client_app_id},
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        audit(request.user, plan.client_app, "plan.updated", plan.name)
        return Response(serializer.data)

    @extend_schema(
        summary="Delete a plan",
        description="Its consumers go back to the default limit.",
        responses={204: None, **DELETE_ERRORS},
    )
    def delete(self, request, plan_id):
        plan = get_plan(request, plan_id)
        plan.delete()
        audit(request.user, plan.client_app, "plan.deleted", plan.name)
        return Response(status=status.HTTP_204_NO_CONTENT)


class ServiceRateLimitView(APIView):
    permission_classes = [CanManageOrReadOnly]

    @extend_schema(
        summary="Show a service's rate limit",
        responses={200: RateLimitSerializer, **READ_ERRORS},
    )
    def get(self, request, service_id):
        service = get_object_or_404(visible_services(request.user), pk=service_id)
        limit = get_object_or_404(RateLimit, service=service)
        return Response(RateLimitSerializer(limit).data)

    @extend_schema(
        summary="Set a service's rate limit",
        request=RateLimitSerializer,
        responses={200: RateLimitSerializer, **WRITE_ERRORS},
    )
    def put(self, request, service_id):
        service = get_object_or_404(visible_services(request.user), pk=service_id)
        serializer = RateLimitSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        limit, _ = RateLimit.objects.update_or_create(
            service=service, defaults=serializer.validated_data
        )
        audit(
            request.user, service.client_app, "rate_limit.set",
            f"{service.name}: {limit.requests_per_minute}/min",
        )
        return Response(RateLimitSerializer(limit).data)

    @extend_schema(
        summary="Remove a service's rate limit",
        responses={204: None, **DELETE_ERRORS},
    )
    def delete(self, request, service_id):
        service = get_object_or_404(visible_services(request.user), pk=service_id)
        get_object_or_404(RateLimit, service=service).delete()
        audit(request.user, service.client_app, "rate_limit.removed", service.name)
        return Response(status=status.HTTP_204_NO_CONTENT)


class ConsumerUsageView(APIView):
    permission_classes = [CanManageOrReadOnly]

    @extend_schema(
        summary="Show a consumer's limits and monthly usage",
        responses={200: UsageSerializer, **READ_ERRORS},
    )
    def get(self, request, consumer_id):
        consumer = get_object_or_404(visible_consumers(request.user), pk=consumer_id)
        return Response(usage_summary(consumer))
