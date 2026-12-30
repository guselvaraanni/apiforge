from rest_framework.views import exception_handler


def error_body(code, message, details=None):
    """Build the error format used by every API."""
    error = {"code": str(code), "message": str(message)}
    if details is not None:
        error["details"] = details
    return {"error": error}


def api_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is None:
        return None

    data = response.data
    is_dict = isinstance(data, dict)

    # Simple JWT sends both a message and a code.
    if is_dict and "detail" in data and "code" in data:
        response.data = error_body(data["code"], data["detail"])
    # Most DRF errors send only a message.
    elif is_dict and len(data) == 1 and "detail" in data:
        code = getattr(data["detail"], "code", None) or "request_error"
        response.data = error_body(code, data["detail"])
    # Everything else is a validation error.
    else:
        response.data = error_body(
            "validation_error", "The request could not be processed.", data
        )
    return response
