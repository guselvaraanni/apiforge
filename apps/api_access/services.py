import logging

from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.api_access.exceptions import AccessWorkflowError
from apps.api_access.models import ApplicationAPIAccess
from apps.applications.models import DeveloperApplication

logger = logging.getLogger("apiforge")


def application_has_approved_access(application, registered_api):
    if application.status != DeveloperApplication.Status.ACTIVE:
        return False
    if not registered_api.is_active:
        return False
    return ApplicationAPIAccess.objects.filter(
        application=application,
        registered_api=registered_api,
        status=ApplicationAPIAccess.Status.APPROVED,
    ).exists()


def request_api_access(*, application, registered_api):
    if application.status != DeveloperApplication.Status.ACTIVE:
        raise AccessWorkflowError(
            "Inactive applications cannot request API access.",
            code="application_inactive",
        )
    if not registered_api.is_active:
        raise AccessWorkflowError(
            "This API is not available for access requests.",
            code="api_inactive",
        )

    with transaction.atomic():
        access = (
            ApplicationAPIAccess.objects.select_for_update()
            .filter(application=application, registered_api=registered_api)
            .first()
        )
        if access is None:
            try:
                access = ApplicationAPIAccess.objects.create(
                    application=application,
                    registered_api=registered_api,
                    status=ApplicationAPIAccess.Status.PENDING,
                )
            except IntegrityError as exc:
                raise AccessWorkflowError(
                    "An access request for this API is already pending.",
                    code="access_request_pending",
                ) from exc
            logger.info(
                "API access requested application_id=%s api_id=%s",
                application.id,
                registered_api.id,
            )
            return access

        if access.status == ApplicationAPIAccess.Status.PENDING:
            raise AccessWorkflowError(
                "An access request for this API is already pending.",
                code="access_request_pending",
            )
        if access.status == ApplicationAPIAccess.Status.APPROVED:
            raise AccessWorkflowError(
                "This application already has access to the requested API.",
                code="access_already_approved",
            )

        access.status = ApplicationAPIAccess.Status.PENDING
        access.requested_at = timezone.now()
        access.reviewed_at = None
        access.reviewed_by = None
        access.save(update_fields=["status", "requested_at", "reviewed_at", "reviewed_by"])
        logger.info(
            "API access re-requested application_id=%s api_id=%s",
            application.id,
            registered_api.id,
        )
        return access


def _review_pending_access(*, access_id, reviewer, new_status):
    with transaction.atomic():
        try:
            access = (
                ApplicationAPIAccess.objects.select_for_update()
                .select_related("application", "registered_api")
                .get(pk=access_id)
            )
        except ApplicationAPIAccess.DoesNotExist as exc:
            raise AccessWorkflowError(
                "Access request was not found.",
                code="not_found",
            ) from exc

        if access.status != ApplicationAPIAccess.Status.PENDING:
            raise AccessWorkflowError(
                "Only pending access requests can be reviewed.",
                code="access_request_not_pending",
            )

        access.status = new_status
        access.reviewed_by = reviewer
        access.reviewed_at = timezone.now()
        access.save(update_fields=["status", "reviewed_by", "reviewed_at"])
        logger.info(
            "API access %s id=%s reviewer_id=%s",
            new_status,
            access.id,
            reviewer.id,
        )
        return access


def approve_api_access(*, access_id, reviewer):
    return _review_pending_access(
        access_id=access_id,
        reviewer=reviewer,
        new_status=ApplicationAPIAccess.Status.APPROVED,
    )


def reject_api_access(*, access_id, reviewer):
    return _review_pending_access(
        access_id=access_id,
        reviewer=reviewer,
        new_status=ApplicationAPIAccess.Status.REJECTED,
    )


def revoke_api_access(*, application, registered_api, reviewer):
    with transaction.atomic():
        try:
            access = ApplicationAPIAccess.objects.select_for_update().get(
                application=application,
                registered_api=registered_api,
            )
        except ApplicationAPIAccess.DoesNotExist as exc:
            raise AccessWorkflowError(
                "API permission was not found.",
                code="not_found",
            ) from exc

        if access.status != ApplicationAPIAccess.Status.APPROVED:
            raise AccessWorkflowError(
                "Only approved API access can be revoked.",
                code="access_not_approved",
            )

        access.status = ApplicationAPIAccess.Status.REVOKED
        access.reviewed_by = reviewer
        access.reviewed_at = timezone.now()
        access.save(update_fields=["status", "reviewed_by", "reviewed_at"])
        logger.info(
            "API access revoked application_id=%s api_id=%s reviewer_id=%s",
            application.id,
            registered_api.id,
            reviewer.id,
        )
        return access
