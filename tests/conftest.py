"""Pytest configuration and fixtures."""

import pytest
from typing import Any, Dict, Generator
from unittest.mock import Mock, AsyncMock, MagicMock
from pathlib import Path
import tempfile

from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client() -> Generator[TestClient, None, None]:
    """
    Create a test client for FastAPI application.

    Yields:
        Test client instance
    """
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def mock_github_event() -> dict:
    """
    Create a mock GitHub pull request event.

    Returns:
        Mock webhook event data
    """
    return {
        "action": "opened",
        "number": 1,
        "pull_request": {
            "id": 1,
            "number": 1,
            "title": "Test PR",
            "body": "Test description",
            "state": "open",
            "user": {
                "login": "testuser",
                "id": 1,
                "type": "User",
            },
            "head": {
                "ref": "feature-branch",
                "sha": "abc123",
            },
            "base": {
                "ref": "main",
                "sha": "def456",
            },
            "html_url": "https://github.com/test/repo/pull/1",
            "diff_url": "https://github.com/test/repo/pull/1.diff",
            "commits": 1,
            "additions": 10,
            "deletions": 5,
            "changed_files": 2,
        },
        "repository": {
            "id": 1,
            "name": "repo",
            "full_name": "test/repo",
            "private": False,
            "owner": {
                "login": "test",
                "id": 1,
                "type": "Organization",
            },
            "html_url": "https://github.com/test/repo",
            "default_branch": "main",
        },
        "installation": {
            "id": 123456,
            "account": {
                "login": "test",
                "id": 1,
                "type": "Organization",
            },
        },
        "sender": {
            "login": "testuser",
            "id": 1,
            "type": "User",
        },
    }


@pytest.fixture
def mock_github_client() -> Mock:
    """Create a mock GitHub client with common methods.

    Returns:
        Mock GitHubClient instance with preconfigured responses
    """
    client = Mock()

    # PR details
    client.get_pr_details = Mock(
        return_value={
            "title": "Test PR",
            "body": "Test description",
            "user": {"login": "testuser"},
            "head_sha": "abc123",
            "base_sha": "def456",
            "changed_files": 2,
            "additions": 10,
            "deletions": 5,
            "files": [
                {
                    "filename": "app/main.py",
                    "status": "modified",
                    "additions": 5,
                    "deletions": 2,
                    "changes": 7,
                },
                {
                    "filename": "tests/test_main.py",
                    "status": "added",
                    "additions": 5,
                    "deletions": 0,
                    "changes": 5,
                },
            ],
        }
    )

    # PR diff
    client.get_pr_diff = Mock(
        return_value="""diff --git a/app/main.py b/app/main.py
--- a/app/main.py
+++ b/app/main.py
@@ -1,5 +1,5 @@
-old line
+new line
"""
    )

    # File content
    client.get_file_content = Mock(return_value="# Test file content\n\ndef main():\n    pass")

    # PR files
    client.get_pull_request_files = Mock(
        return_value=[
            {"filename": "app/main.py", "status": "modified", "patch": "@@ -1 +1 @@\n-old\n+new"},
        ]
    )

    # Post comment (async)
    client.post_pr_comment = AsyncMock(return_value=None)

    # Create review
    client.create_review = AsyncMock(return_value={"id": 12345})

    # Update commit status
    client.update_commit_status = Mock(return_value=None)

    return client


@pytest.fixture
def mock_gemini_client() -> AsyncMock:
    """Create a mock Gemini client with async methods.

    Returns:
        AsyncMock GeminiClient instance with preconfigured responses
    """
    client = AsyncMock()

    # Create mock response class
    class MockExplanationResponse:
        def __init__(self) -> None:
            self.explanation = "This is a test explanation of the code."
            self.tokens_used = 150
            self.cost_usd = 0.0015

    class MockAnalysisResponse:
        def __init__(self) -> None:
            self.findings = [
                {
                    "type": "security",
                    "severity": "HIGH",
                    "title": "Potential SQL Injection",
                    "description": "User input used directly in SQL query",
                    "recommendation": "Use parameterized queries",
                    "file": "app/db.py",
                    "line": 42,
                }
            ]
            self.summary = "Found 1 security issue"
            self.tokens_used = 200
            self.cost_usd = 0.002

    # Mock generate_text
    client.generate_text = AsyncMock(return_value=MockExplanationResponse())

    # Mock analyze_code
    client.analyze_code = AsyncMock(return_value=MockAnalysisResponse())

    # Mock generate_review_summary
    client.generate_review_summary = AsyncMock(
        return_value="## Summary\nCode review completed with 1 finding."
    )

    # Model config
    client.model_config = Mock()
    client.model_config.model_name = "gemini-2.5-flash"
    client.model_config.temperature = 0.2

    return client


@pytest.fixture
def mock_issue_comment_event() -> Dict[str, Any]:
    """Create a mock GitHub issue comment event.

    Returns:
        Mock issue comment webhook event data
    """
    return {
        "action": "created",
        "issue": {
            "number": 1,
            "title": "Test PR",
            "body": "Test description",
            "user": {"login": "author", "id": 1, "type": "User"},
            "pull_request": {"url": "https://api.github.com/repos/test/repo/pulls/1"},
        },
        "comment": {
            "id": 12345,
            "body": "/explain app/main.py",
            "user": {"login": "commenter", "id": 2, "type": "User"},
            "created_at": "2024-01-15T10:00:00Z",
        },
        "repository": {
            "id": 1,
            "name": "repo",
            "full_name": "test/repo",
            "private": False,
            "owner": {"login": "test", "id": 1, "type": "Organization"},
            "html_url": "https://github.com/test/repo",
            "default_branch": "main",
        },
        "installation": {"id": 123456},
        "sender": {"login": "commenter", "id": 2, "type": "User"},
    }


@pytest.fixture
def temp_data_dir() -> Generator[Path, None, None]:
    """Create a temporary data directory for tests.

    Yields:
        Path to temporary directory that is cleaned up after test
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def sample_diff() -> str:
    """Sample git diff content for testing.

    Returns:
        Multi-file diff string
    """
    return """diff --git a/app/main.py b/app/main.py
index 1234567..abcdefg 100644
--- a/app/main.py
+++ b/app/main.py
@@ -10,6 +10,12 @@ from fastapi import FastAPI

 app = FastAPI()

+@app.get("/health")
+def health():
+    \"\"\"Health check endpoint.\"\"\"
+    return {"status": "ok"}
+
+
 @app.get("/")
 def root():
     return {"message": "Hello"}
diff --git a/tests/test_main.py b/tests/test_main.py
new file mode 100644
index 0000000..1111111
--- /dev/null
+++ b/tests/test_main.py
@@ -0,0 +1,10 @@
+\"\"\"Tests for main module.\"\"\"
+
+def test_health():
+    \"\"\"Test health endpoint.\"\"\"
+    assert True
"""


@pytest.fixture
def sample_code() -> str:
    """Sample Python code for testing.

    Returns:
        Python code string with class and function
    """
    return '''"""Sample module for testing."""

from typing import Optional


class MyClass:
    """A sample class for testing."""

    def __init__(self, value: int) -> None:
        """Initialize with a value.

        Args:
            value: The initial value
        """
        self.value = value

    def process(self) -> int:
        """Process and return doubled value.

        Returns:
            The value multiplied by 2
        """
        return self.value * 2

    def validate(self, other: Optional[int] = None) -> bool:
        """Validate the value.

        Args:
            other: Optional value to compare against

        Returns:
            True if valid, False otherwise
        """
        if other is not None:
            return self.value == other
        return self.value > 0


def my_function(x: int, y: int = 10) -> int:
    """A sample function for testing.

    Args:
        x: First number
        y: Second number (default 10)

    Returns:
        Sum of x and y
    """
    return x + y


async def async_function(data: str) -> str:
    """An async function for testing.

    Args:
        data: Input string

    Returns:
        Processed string
    """
    return f"Processed: {data}"
'''


@pytest.fixture
def sample_vulnerable_code() -> str:
    """Sample code with security vulnerabilities for testing.

    Returns:
        Python code with intentional security issues
    """
    return '''"""Module with intentional vulnerabilities for testing."""

import sqlite3
import os

# SQL Injection vulnerability
def get_user(user_id):
    conn = sqlite3.connect("db.sqlite")
    cursor = conn.cursor()
    query = f"SELECT * FROM users WHERE id = {user_id}"
    cursor.execute(query)
    return cursor.fetchone()

# Hardcoded secret
API_KEY = "sk-1234567890abcdefghijklmnopqrstuvwxyz"
PASSWORD = "supersecretpassword123"

# Path traversal vulnerability
def read_file(filename):
    path = "../data/" + filename
    with open(path) as f:
        return f.read()

# Command injection vulnerability
def run_command(user_input):
    os.system(f"echo {user_input}")
'''


@pytest.fixture
def workflow_state() -> Dict[str, Any]:
    """Create a sample workflow state for testing.

    Returns:
        WorkflowState-compatible dictionary
    """
    return {
        "pr_data": {
            "repo_name": "test/repo",
            "pr_number": 1,
            "installation_id": 123456,
            "title": "Test PR",
            "body": "Test description",
            "author": "testuser",
            "head_sha": "abc123",
            "base_sha": "def456",
            "diff": "+ new line\n- old line",
            "files": [
                {"filename": "app/main.py", "status": "modified"},
            ],
        },
        "review_results": [],
        "current_step": "initialized",
        "error": None,
        "metadata": {
            "created_at": "2024-01-15T10:00:00Z",
            "updated_at": "2024-01-15T10:00:00Z",
            "total_cost_usd": 0.0,
            "total_tokens": 0,
            "model_calls": 0,
        },
    }
