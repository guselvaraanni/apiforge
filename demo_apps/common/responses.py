"""Helpers for reading requests and sending JSON responses in demo apps."""

import json

from django.http import JsonResponse

from config.exceptions import error_body


# JsonResponse is ready to send, so the gateway can call views directly.
def ok(data, status=200):
    return JsonResponse(data, status=status, safe=False)


def created(data):
    return ok(data, status=201)


def error(code, message, status=400):
    return JsonResponse(error_body(code, message), status=status)


def not_found(name):
    return error("not_found", f"{name} not found.", status=404)


def method_not_allowed():
    return error("method_not_allowed", "This method is not allowed.", status=405)


def read_body(request, fields, required=True):
    """Read the allowed fields from a JSON body.

    Returns (data, None) or (None, error_response).
    Use required=False for updates, where every field is optional.
    """
    try:
        body = json.loads(request.body)
    except ValueError:
        body = None
    if not isinstance(body, dict):
        return None, error("invalid_json", "Send a JSON object.")

    # Unknown fields are dropped.
    data = {field: body[field] for field in fields if field in body}

    if required:
        missing = [field for field in fields if data.get(field) in (None, "")]
        if missing:
            message = "Missing fields: " + ", ".join(missing)
            return None, error("validation_error", message)

    return data, None
