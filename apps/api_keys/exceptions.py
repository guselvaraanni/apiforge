class APIKeyError(Exception):
    def __init__(self, message, code="api_key_error"):
        super().__init__(message)
        self.message = message
        self.code = code
