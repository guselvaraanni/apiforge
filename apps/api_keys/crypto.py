import hashlib
import hmac
import secrets

from django.conf import settings

API_KEY_PREFIX = "sk_live_"
DISPLAY_PREFIX_LENGTH = 16


def generate_raw_api_key():
    return f"{API_KEY_PREFIX}{secrets.token_urlsafe(32)}"


def hash_api_key(raw_key):
    secret = settings.API_KEY_HASH_SECRET.encode("utf-8")
    return hmac.new(secret, raw_key.encode("utf-8"), hashlib.sha256).hexdigest()


def display_prefix(raw_key):
    return raw_key[:DISPLAY_PREFIX_LENGTH]
