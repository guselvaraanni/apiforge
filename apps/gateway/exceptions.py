class GatewayError(Exception):
    def __init__(self, message, code, status_code, headers=None):
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code
        self.headers = headers or {}
        self.application = None
        self.registered_api = None
        self.api_key = None
