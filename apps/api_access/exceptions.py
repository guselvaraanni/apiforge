class AccessWorkflowError(Exception):
    def __init__(self, message, code="access_workflow_error"):
        super().__init__(message)
        self.message = message
        self.code = code
