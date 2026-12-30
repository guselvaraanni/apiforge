import logging

from apps.analytics.masking import hide_keys, response_preview
from apps.analytics.models import ProcessStep, RequestLog
from apps.client_apps.services import visible_client_apps

logger = logging.getLogger("apiforge")


def record_request(request, request_id, response, duration_ms, context, error_code=""):
    """Save one gateway request. context holds whatever the gateway found."""
    api_key = context.get("api_key")
    log = RequestLog.objects.create(
        request_id=request_id,
        client_app=context.get("client_app"),
        consumer=api_key.consumer if api_key else None,
        endpoint=context.get("endpoint"),
        api_key=api_key,
        # The caller controls these lengths, so trim them to fit.
        end_user=hide_keys(request.headers.get("X-End-User", "").strip())[:150],
        method=request.method[:10],
        path=hide_keys(request.path)[:255],
        status=response.status_code,
        duration_ms=duration_ms,
        error_code=error_code,
        response_preview=response_preview(response),
    )
    ProcessStep.objects.bulk_create(
        ProcessStep(
            request_log=log, step=step, result=result, detail=hide_keys(detail)[:255]
        )
        for step, result, detail in context.get("steps", [])
    )
    logger.info(
        "Request %s %s %s status=%s duration_ms=%s",
        request_id, log.method, log.path, log.status, duration_ms,
    )
    return log


def visible_logs(user):
    # Only super admins see logs that belong to no client app.
    if user.is_super_admin:
        return RequestLog.objects.all()
    return RequestLog.objects.filter(client_app__in=visible_client_apps(user))
