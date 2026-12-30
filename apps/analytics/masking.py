"""Hide secrets before anything is saved to the logs."""

import json
import re

MASK = "***"
PREVIEW_LENGTH = 1000
# Matched inside field names, so "access_token" and "apiKey" are caught too.
SENSITIVE_WORDS = ("password", "passwd", "secret", "token", "apikey", "authorization", "credential")
RAW_KEY = re.compile(r"sk_live_[A-Za-z0-9_-]+")


def hide_keys(text):
    return RAW_KEY.sub(MASK, text)


def is_sensitive(name):
    name = re.sub(r"[^a-z]", "", name.lower())
    return any(word in name for word in SENSITIVE_WORDS)


def mask(data):
    """Return a copy of the data with sensitive fields hidden."""
    if isinstance(data, dict):
        return {
            name: MASK if is_sensitive(name) else mask(value)
            for name, value in data.items()
        }
    if isinstance(data, list):
        return [mask(item) for item in data]
    if isinstance(data, str):
        return hide_keys(data)
    return data


def response_preview(response):
    """Return the start of a response body, safe to store."""
    if getattr(response, "streaming", False):
        return "[streaming response]"
    if not response.content:
        return ""
    try:
        data = json.loads(response.content)
    except ValueError:
        # Fields can't be found reliably outside JSON.
        return "[non-JSON response]"
    # Mask first, because cut-off JSON can't be parsed.
    return hide_keys(json.dumps(mask(data)))[:PREVIEW_LENGTH]
