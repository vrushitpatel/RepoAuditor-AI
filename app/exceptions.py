"""Custom exception hierarchy for RepoAuditor AI.

This module provides a structured exception hierarchy for better error handling,
logging, and debugging across the application.
"""

from typing import Any, Dict, List, Optional


class RepoAuditorError(Exception):
    """Base exception for all RepoAuditor AI errors.

    All custom exceptions in the application should inherit from this class
    to enable consistent error handling and logging.

    Attributes:
        message: Human-readable error message
        details: Additional context about the error
        cause: The original exception that caused this error
    """

    def __init__(
        self,
        message: str,
        details: Optional[Dict[str, Any]] = None,
        cause: Optional[Exception] = None,
    ):
        self.message = message
        self.details = details or {}
        self.cause = cause
        super().__init__(self.message)

    def __str__(self) -> str:
        if self.cause:
            return f"{self.message} (caused by: {self.cause})"
        return self.message

    def to_dict(self) -> Dict[str, Any]:
        """Convert exception to dictionary for logging/serialization."""
        return {
            "error_type": self.__class__.__name__,
            "message": self.message,
            "details": self.details,
            "cause": str(self.cause) if self.cause else None,
        }


# =============================================================================
# GitHub Integration Exceptions
# =============================================================================


class GitHubError(RepoAuditorError):
    """Base exception for GitHub-related errors."""
    pass


class GitHubAuthenticationError(GitHubError):
    """GitHub authentication failed.

    Raised when:
    - JWT token generation fails
    - Private key is invalid
    - App installation token cannot be obtained
    - Credentials are expired
    """
    pass


class GitHubRateLimitError(GitHubError):
    """GitHub API rate limit exceeded.

    Attributes:
        reset_at: ISO timestamp when the rate limit resets
        remaining: Number of requests remaining (usually 0)
    """

    def __init__(
        self,
        message: str = "GitHub API rate limit exceeded",
        reset_at: Optional[str] = None,
        remaining: int = 0,
        **kwargs: Any,
    ):
        super().__init__(message, **kwargs)
        self.reset_at = reset_at
        self.remaining = remaining


class GitHubResourceNotFoundError(GitHubError):
    """GitHub resource not found (404 error).

    Raised when:
    - Repository does not exist or is not accessible
    - Pull request does not exist
    - File or branch not found
    - User or organization not found
    """

    def __init__(
        self,
        resource_type: str,
        resource_id: str,
        **kwargs: Any,
    ):
        message = f"{resource_type} not found: {resource_id}"
        super().__init__(message, **kwargs)
        self.resource_type = resource_type
        self.resource_id = resource_id


class GitHubAPIError(GitHubError):
    """General GitHub API error.

    Raised for non-specific API errors like:
    - Server errors (5xx)
    - Validation errors (422)
    - Permission denied (403, not rate limit)
    """

    def __init__(
        self,
        message: str,
        status_code: Optional[int] = None,
        response_body: Optional[str] = None,
        **kwargs: Any,
    ):
        super().__init__(message, **kwargs)
        self.status_code = status_code
        self.response_body = response_body


class GitHubWebhookError(GitHubError):
    """Error processing GitHub webhook."""
    pass


# =============================================================================
# AI/Gemini Exceptions
# =============================================================================


class AIError(RepoAuditorError):
    """Base exception for AI-related errors."""
    pass


class AIRateLimitError(AIError):
    """AI API rate limit exceeded.

    Raised when Gemini API returns 429 or similar rate limit error.
    """

    def __init__(
        self,
        message: str = "AI API rate limit exceeded",
        retry_after: Optional[int] = None,
        **kwargs: Any,
    ):
        super().__init__(message, **kwargs)
        self.retry_after = retry_after


class AIResponseParseError(AIError):
    """Failed to parse AI response.

    Raised when:
    - Response is not valid JSON
    - Required fields are missing
    - Response format is unexpected
    """

    def __init__(
        self,
        message: str = "Failed to parse AI response",
        raw_response: Optional[str] = None,
        **kwargs: Any,
    ):
        super().__init__(message, **kwargs)
        self.raw_response = raw_response


class AITimeoutError(AIError):
    """AI API request timed out.

    Raised when the AI model takes too long to respond.
    """

    def __init__(
        self,
        message: str = "AI request timed out",
        timeout_seconds: Optional[float] = None,
        **kwargs: Any,
    ):
        super().__init__(message, **kwargs)
        self.timeout_seconds = timeout_seconds


class AIConfigurationError(AIError):
    """AI configuration error.

    Raised when:
    - API key is invalid or missing
    - Model name is invalid
    - Configuration is incomplete
    """
    pass


class AIContentError(AIError):
    """AI content generation error.

    Raised when:
    - Content is blocked by safety filters
    - Input is too long
    - Content cannot be generated
    """
    pass


# =============================================================================
# Workflow Exceptions
# =============================================================================


class WorkflowError(RepoAuditorError):
    """Base exception for workflow-related errors."""
    pass


class WorkflowStateError(WorkflowError):
    """Invalid workflow state.

    Raised when:
    - Required state fields are missing
    - State validation fails
    - State type is incorrect
    """

    def __init__(
        self,
        message: str,
        missing_fields: Optional[List[str]] = None,
        **kwargs: Any,
    ):
        super().__init__(message, **kwargs)
        self.missing_fields = missing_fields or []


class WorkflowTimeoutError(WorkflowError):
    """Workflow execution timed out.

    Raised when a workflow takes longer than the configured timeout.
    """

    def __init__(
        self,
        message: str = "Workflow execution timed out",
        workflow_name: Optional[str] = None,
        timeout_seconds: Optional[float] = None,
        **kwargs: Any,
    ):
        super().__init__(message, **kwargs)
        self.workflow_name = workflow_name
        self.timeout_seconds = timeout_seconds


class WorkflowExecutionError(WorkflowError):
    """Error during workflow node execution.

    Raised when a specific node in the workflow fails.
    """

    def __init__(
        self,
        node_name: str,
        message: str,
        **kwargs: Any,
    ):
        full_message = f"Error in node '{node_name}': {message}"
        super().__init__(full_message, **kwargs)
        self.node_name = node_name


class WorkflowNodeError(WorkflowError):
    """A workflow node encountered an error."""

    def __init__(
        self,
        node_name: str,
        message: str,
        **kwargs: Any,
    ):
        super().__init__(f"Node '{node_name}' failed: {message}", **kwargs)
        self.node_name = node_name


# =============================================================================
# Command Exceptions
# =============================================================================


class CommandError(RepoAuditorError):
    """Base exception for command-related errors."""
    pass


class UnknownCommandError(CommandError):
    """Unknown command received.

    Raised when a user invokes a command that is not registered.
    """

    def __init__(
        self,
        command: str,
        available_commands: Optional[List[str]] = None,
        **kwargs: Any,
    ):
        message = f"Unknown command: /{command}"
        super().__init__(message, **kwargs)
        self.command = command
        self.available_commands = available_commands or []


class CommandValidationError(CommandError):
    """Command validation failed.

    Raised when:
    - Required arguments are missing
    - Argument format is invalid
    - Command cannot be executed in current context
    """
    pass


class CommandExecutionError(CommandError):
    """Command execution failed.

    Raised when a command fails during execution (not validation).
    """

    def __init__(
        self,
        command: str,
        message: str,
        **kwargs: Any,
    ):
        full_message = f"Command '{command}' failed: {message}"
        super().__init__(full_message, **kwargs)
        self.command = command


# =============================================================================
# Webhook Exceptions
# =============================================================================


class WebhookError(RepoAuditorError):
    """Base exception for webhook-related errors."""
    pass


class WebhookSignatureError(WebhookError):
    """Webhook signature verification failed.

    Raised when:
    - Signature header is missing
    - Signature does not match computed HMAC
    - Signature format is invalid
    """
    pass


class WebhookPayloadError(WebhookError):
    """Invalid webhook payload.

    Raised when:
    - Payload is not valid JSON
    - Required fields are missing
    - Event type is unsupported
    """

    def __init__(
        self,
        message: str,
        event_type: Optional[str] = None,
        **kwargs: Any,
    ):
        super().__init__(message, **kwargs)
        self.event_type = event_type


# =============================================================================
# Integration Exceptions
# =============================================================================


class IntegrationError(RepoAuditorError):
    """Base exception for external integration errors."""
    pass


class JIRAIntegrationError(IntegrationError):
    """JIRA integration error.

    Note: The JIRA client also has its own exception hierarchy
    (JIRAError, JIRAAuthenticationError, etc.) which are preserved
    for backward compatibility.
    """
    pass


# =============================================================================
# Validation Exceptions
# =============================================================================


class ValidationError(RepoAuditorError):
    """Input validation failed.

    Raised when:
    - User input is invalid
    - Data does not match expected schema
    - Required fields are missing
    """

    def __init__(
        self,
        message: str,
        field: Optional[str] = None,
        value: Optional[Any] = None,
        **kwargs: Any,
    ):
        super().__init__(message, **kwargs)
        self.field = field
        self.value = value


class ConfigurationError(RepoAuditorError):
    """Configuration error.

    Raised when:
    - Required environment variables are missing
    - Configuration values are invalid
    - Settings validation fails
    """
    pass


# =============================================================================
# Rate Limiting Exceptions
# =============================================================================


class RateLimitError(RepoAuditorError):
    """Rate limit exceeded.

    This is a general rate limit error for application-level rate limiting,
    distinct from GitHubRateLimitError and AIRateLimitError which are for
    external API rate limits.
    """

    def __init__(
        self,
        message: str,
        limit_type: str,
        limit: int,
        window: str,
        **kwargs: Any,
    ):
        super().__init__(message, **kwargs)
        self.limit_type = limit_type
        self.limit = limit
        self.window = window
