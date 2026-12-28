from rest_framework.throttling import SimpleRateThrottle


class LoginRateThrottle(SimpleRateThrottle):
    """Limit login attempts per client IP.

    DRF's AnonRateThrottle skips authenticated callers, so sending any valid
    JWT would bypass it. This one always counts by IP address.
    """

    scope = "login"

    def get_cache_key(self, request, view):
        return self.cache_format % {
            "scope": self.scope,
            "ident": self.get_ident(request),
        }
