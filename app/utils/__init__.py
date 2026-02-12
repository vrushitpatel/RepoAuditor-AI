"""Utility functions and classes."""

from app.utils.cache import SimpleCache, get_cache
from app.utils.code_fetcher import CodeFetcher
from app.utils.comment_formatter import ReviewCommentFormatter
from app.utils.decorators import handle_errors, log_execution, rate_limited
from app.utils.finding_cache import (
    CachedFinding,
    FindingCache,
    FindingCacheManager,
    get_finding_cache,
)
from app.utils.helpers import (
    extract_error_context,
    format_cost,
    format_duration,
    format_tokens,
    generate_commit_cache_key,
    generate_execution_summary,
    generate_pr_cache_key,
    is_retryable_error,
    mark_pr_as_reviewed,
    should_skip_review,
    validate_webhook_payload,
)
from app.utils.jira_formatter import JIRAFormatter
from app.utils.logger import (
    LogContext,
    clear_request_id,
    get_request_id,
    log_function_call,
    log_performance,
    set_request_id,
    setup_logger,
)
from app.utils.project_detector import ProjectDetector, ProjectInfo
from app.utils.rate_limiter import RateLimitExceeded, RateLimiter, get_rate_limiter
from app.utils.retry import retry

__all__ = [
    # Cache
    "SimpleCache",
    "get_cache",
    # Code Fetcher
    "CodeFetcher",
    # Comment Formatter
    "ReviewCommentFormatter",
    # Decorators
    "rate_limited",
    "log_execution",
    "handle_errors",
    # Finding Cache
    "CachedFinding",
    "FindingCache",
    "FindingCacheManager",
    "get_finding_cache",
    # Helpers
    "generate_pr_cache_key",
    "generate_commit_cache_key",
    "should_skip_review",
    "mark_pr_as_reviewed",
    "format_duration",
    "format_cost",
    "format_tokens",
    "generate_execution_summary",
    "validate_webhook_payload",
    "extract_error_context",
    "is_retryable_error",
    # JIRA Formatter
    "JIRAFormatter",
    # Logger
    "setup_logger",
    "log_function_call",
    "log_performance",
    "set_request_id",
    "clear_request_id",
    "get_request_id",
    "LogContext",
    # Project Detector
    "ProjectInfo",
    "ProjectDetector",
    # Rate Limiter
    "RateLimitExceeded",
    "RateLimiter",
    "get_rate_limiter",
    # Retry
    "retry",
]
