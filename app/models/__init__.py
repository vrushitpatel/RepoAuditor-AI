"""Data models for RepoAuditor AI."""

from app.models.commands import Command, CommandError
from app.models.jira_models import (
    CreateIssueRequest,
    JIRAComment,
    JIRAConfig,
    JIRAErrorResponse,
    JIRAIssue,
    JIRAIssueFields,
    JIRAPriority,
    JIRASearchResult,
    JIRAUser,
)
from app.models.review_findings import (
    CodeLocation,
    ExplanationResponse,
    Finding,
    FindingType,
    FixSuggestion,
    ModelConfig,
    ReviewAnalysis,
    Severity,
)
from app.models.webhook_events import (
    Comment,
    FileChange,
    Installation,
    Issue,
    IssueCommentEvent,
    PullRequest,
    PullRequestEvent,
    PullRequestReviewComment,
    PullRequestReviewCommentEvent,
    Repository,
    ReviewComment,
    ReviewResult,
    User,
)

__all__ = [
    # Commands
    "Command",
    "CommandError",
    # JIRA Models
    "JIRAUser",
    "JIRAIssueFields",
    "JIRAIssue",
    "JIRAComment",
    "JIRASearchResult",
    "JIRAErrorResponse",
    "JIRAConfig",
    "JIRAPriority",
    "CreateIssueRequest",
    # Review Findings
    "Severity",
    "FindingType",
    "CodeLocation",
    "Finding",
    "ReviewAnalysis",
    "ExplanationResponse",
    "FixSuggestion",
    "ModelConfig",
    # Webhook Events
    "User",
    "Repository",
    "PullRequest",
    "Installation",
    "PullRequestEvent",
    "FileChange",
    "ReviewComment",
    "ReviewResult",
    "Comment",
    "Issue",
    "IssueCommentEvent",
    "PullRequestReviewComment",
    "PullRequestReviewCommentEvent",
]
