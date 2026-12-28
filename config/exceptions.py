from rest_framework.views import exception_handler


def api_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is None:
        return None

    payload = response.data
    if isinstance(payload, dict) and "detail" in payload and len(payload) == 1:
        detail = payload["detail"]
        code = getattr(detail, "code", None) or "request_error"
        response.data = {
            "error": {
                "code": str(code),
                "message": str(detail),
            }
        }
        return response

    # Simple JWT reports bad tokens as {"detail": ..., "code": ...}.
    if isinstance(payload, dict) and {"detail", "code"} <= payload.keys():
        response.data = {
            "error": {
                "code": str(payload["code"]),
                "message": str(payload["detail"]),
            }
        }
        return response

    response.data = {
        "error": {
            "code": "validation_error",
            "message": "The request could not be processed.",
            "details": payload,
        }
    }
    return response
