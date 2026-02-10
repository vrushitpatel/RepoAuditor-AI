"""Unit tests for base agent functionality."""

import pytest
from unittest.mock import Mock, patch

from app.agents.base_agent import (
    BaseAgent,
    SimpleAgent,
    AgentContext,
    AgentResponse,
)


class TestAgentContext:
    """Tests for AgentContext dataclass."""

    def test_required_fields(self, mock_github_client: Mock) -> None:
        """Test that required fields are set correctly."""
        context = AgentContext(
            github_client=mock_github_client,
            repo_name="owner/repo",
            pr_number=42,
            installation_id=12345,
        )

        assert context.repo_name == "owner/repo"
        assert context.pr_number == 42
        assert context.installation_id == 12345
        assert context.github_client == mock_github_client

    def test_optional_fields_default_values(self, mock_github_client: Mock) -> None:
        """Test that optional fields have correct defaults."""
        context = AgentContext(
            github_client=mock_github_client,
            repo_name="owner/repo",
            pr_number=1,
            installation_id=12345,
        )

        assert context.pr_title == ""
        assert context.pr_description == ""
        assert context.pr_author == ""
        assert context.head_sha == ""
        assert context.base_sha == ""
        assert context.command == ""
        assert context.command_args == ""
        assert context.commenter == ""
        assert context.comment_id == 0
        assert context.gemini_client is None

    def test_metadata_initialized_to_empty_dict(self, mock_github_client: Mock) -> None:
        """Test that metadata is initialized to empty dict if not provided."""
        context = AgentContext(
            github_client=mock_github_client,
            repo_name="owner/repo",
            pr_number=1,
            installation_id=12345,
        )

        assert context.metadata == {}
        assert isinstance(context.metadata, dict)

    def test_metadata_can_be_modified(self, mock_github_client: Mock) -> None:
        """Test that metadata can be modified after creation."""
        context = AgentContext(
            github_client=mock_github_client,
            repo_name="owner/repo",
            pr_number=1,
            installation_id=12345,
        )

        context.metadata["key"] = "value"
        context.metadata["count"] = 42

        assert context.metadata["key"] == "value"
        assert context.metadata["count"] == 42

    def test_full_context_initialization(
        self, mock_github_client: Mock, mock_gemini_client: Mock
    ) -> None:
        """Test initialization with all fields."""
        context = AgentContext(
            github_client=mock_github_client,
            repo_name="owner/repo",
            pr_number=123,
            installation_id=456,
            pr_title="Test PR Title",
            pr_description="Test description",
            pr_author="testuser",
            head_sha="abc123",
            base_sha="def456",
            command="explain",
            command_args="app/main.py",
            commenter="reviewer",
            comment_id=789,
            gemini_client=mock_gemini_client,
            metadata={"custom": "data"},
        )

        assert context.pr_title == "Test PR Title"
        assert context.pr_description == "Test description"
        assert context.pr_author == "testuser"
        assert context.head_sha == "abc123"
        assert context.base_sha == "def456"
        assert context.command == "explain"
        assert context.command_args == "app/main.py"
        assert context.commenter == "reviewer"
        assert context.comment_id == 789
        assert context.gemini_client == mock_gemini_client
        assert context.metadata == {"custom": "data"}


class TestAgentResponse:
    """Tests for AgentResponse dataclass."""

    def test_success_response(self) -> None:
        """Test creating a successful response."""
        response = AgentResponse(success=True, message="Operation completed!")

        assert response.success is True
        assert response.message == "Operation completed!"
        assert response.metadata == {}

    def test_error_response(self) -> None:
        """Test creating an error response."""
        response = AgentResponse(
            success=False,
            message="Something went wrong",
            metadata={"error": "details", "code": 500},
        )

        assert response.success is False
        assert response.message == "Something went wrong"
        assert response.metadata["error"] == "details"
        assert response.metadata["code"] == 500

    def test_metadata_initialized_to_empty_dict(self) -> None:
        """Test that metadata defaults to empty dict."""
        response = AgentResponse(success=True, message="OK")

        assert response.metadata == {}
        assert isinstance(response.metadata, dict)

    def test_response_with_metadata(self) -> None:
        """Test response with metadata."""
        response = AgentResponse(
            success=True,
            message="Analysis complete",
            metadata={
                "tokens_used": 150,
                "cost_usd": 0.0015,
                "model": "gemini-2.5-flash",
            },
        )

        assert response.metadata["tokens_used"] == 150
        assert response.metadata["cost_usd"] == 0.0015
        assert response.metadata["model"] == "gemini-2.5-flash"


class ConcreteAgent(BaseAgent):
    """Concrete implementation of BaseAgent for testing."""

    def __init__(self, name: str = "TestAgent", description: str = "Test agent"):
        super().__init__(name, description)
        self.handle_called = False
        self.handle_context = None

    async def handle(self, context: AgentContext) -> AgentResponse:
        """Store context and return success."""
        self.handle_called = True
        self.handle_context = context
        return AgentResponse(success=True, message="Handled!")


class FailingAgent(BaseAgent):
    """Agent that always fails for testing error handling."""

    def __init__(self):
        super().__init__("FailingAgent", "Always fails")

    async def handle(self, context: AgentContext) -> AgentResponse:
        """Always raise an error."""
        raise ValueError("Intentional test failure")


class TestBaseAgent:
    """Tests for BaseAgent class."""

    def test_initialization(self) -> None:
        """Test agent initialization."""
        agent = ConcreteAgent("MyAgent", "My description")

        assert agent.name == "MyAgent"
        assert agent.description == "My description"
        assert agent.logger is not None

    @pytest.mark.asyncio
    async def test_handle_is_called(self, mock_github_client: Mock) -> None:
        """Test that handle method is called with context."""
        agent = ConcreteAgent()
        context = AgentContext(
            github_client=mock_github_client,
            repo_name="owner/repo",
            pr_number=1,
            installation_id=12345,
        )

        response = await agent.handle(context)

        assert agent.handle_called is True
        assert agent.handle_context == context
        assert response.success is True

    def test_create_error_response(self) -> None:
        """Test error response creation."""
        agent = ConcreteAgent()
        error = ValueError("Something went wrong")

        response = agent.create_error_response(error)

        assert response.success is False
        assert "Something went wrong" in response.message
        assert "Command Failed" in response.message
        assert response.metadata["error"] == "Something went wrong"
        assert response.metadata["error_type"] == "ValueError"

    def test_create_error_response_different_error_types(self) -> None:
        """Test error response with different exception types."""
        agent = ConcreteAgent()

        # Test with RuntimeError
        runtime_error = RuntimeError("Runtime issue")
        response = agent.create_error_response(runtime_error)
        assert response.metadata["error_type"] == "RuntimeError"

        # Test with KeyError
        key_error = KeyError("missing_key")
        response = agent.create_error_response(key_error)
        assert response.metadata["error_type"] == "KeyError"

        # Test with custom exception
        class CustomError(Exception):
            pass

        custom_error = CustomError("Custom issue")
        response = agent.create_error_response(custom_error)
        assert response.metadata["error_type"] == "CustomError"

    def test_log_start(self, mock_github_client: Mock) -> None:
        """Test that log_start logs correctly."""
        agent = ConcreteAgent("TestAgent", "Test")
        context = AgentContext(
            github_client=mock_github_client,
            repo_name="owner/repo",
            pr_number=42,
            installation_id=12345,
            command="explain",
            command_args="app/main.py",
        )

        with patch.object(agent.logger, "info") as mock_log:
            agent.log_start(context)

            mock_log.assert_called_once()
            call_args = mock_log.call_args
            assert "TestAgent" in call_args[0][0]
            assert "owner/repo" in call_args[0][0]
            assert "42" in call_args[0][0]

    def test_log_success(self, mock_github_client: Mock) -> None:
        """Test that log_success logs correctly."""
        agent = ConcreteAgent("TestAgent", "Test")
        context = AgentContext(
            github_client=mock_github_client,
            repo_name="owner/repo",
            pr_number=42,
            installation_id=12345,
        )

        with patch.object(agent.logger, "info") as mock_log:
            agent.log_success(context, metadata={"tokens": 100})

            mock_log.assert_called_once()
            call_args = mock_log.call_args
            assert "completed successfully" in call_args[0][0]

    def test_log_error(self, mock_github_client: Mock) -> None:
        """Test that log_error logs correctly."""
        agent = ConcreteAgent("TestAgent", "Test")
        context = AgentContext(
            github_client=mock_github_client,
            repo_name="owner/repo",
            pr_number=42,
            installation_id=12345,
        )
        error = ValueError("Test error")

        with patch.object(agent.logger, "error") as mock_log:
            agent.log_error(context, error)

            mock_log.assert_called_once()
            call_args = mock_log.call_args
            assert "failed" in call_args[0][0]
            assert call_args[1]["exc_info"] is True


class TestSimpleAgent:
    """Tests for SimpleAgent class."""

    @pytest.mark.asyncio
    async def test_template_response(self, mock_github_client: Mock) -> None:
        """Test that template is formatted correctly."""
        agent = SimpleAgent(
            name="HelpAgent",
            description="Shows help",
            response_template="Help for {repo_name} PR #{pr_number}",
        )

        context = AgentContext(
            github_client=mock_github_client,
            repo_name="owner/repo",
            pr_number=42,
            installation_id=12345,
        )

        response = await agent.handle(context)

        assert response.success is True
        assert "owner/repo" in response.message
        assert "42" in response.message

    @pytest.mark.asyncio
    async def test_template_with_all_fields(self, mock_github_client: Mock) -> None:
        """Test template with all available fields."""
        agent = SimpleAgent(
            name="TestAgent",
            description="Test",
            response_template="Repo: {repo_name}, PR: {pr_number}, Cmd: {command}, Args: {command_args}",
        )

        context = AgentContext(
            github_client=mock_github_client,
            repo_name="owner/repo",
            pr_number=123,
            installation_id=12345,
            command="explain",
            command_args="file.py",
        )

        response = await agent.handle(context)

        assert "owner/repo" in response.message
        assert "123" in response.message
        assert "explain" in response.message
        assert "file.py" in response.message

    @pytest.mark.asyncio
    async def test_handles_format_error(self, mock_github_client: Mock) -> None:
        """Test that format errors are handled gracefully."""
        agent = SimpleAgent(
            name="BadAgent",
            description="Has bad template",
            response_template="Missing {undefined_field}",
        )

        context = AgentContext(
            github_client=mock_github_client,
            repo_name="owner/repo",
            pr_number=1,
            installation_id=12345,
        )

        response = await agent.handle(context)

        # Should return error response, not crash
        assert response.success is False
        assert "Command Failed" in response.message

    @pytest.mark.asyncio
    async def test_empty_template(self, mock_github_client: Mock) -> None:
        """Test with empty template."""
        agent = SimpleAgent(
            name="EmptyAgent",
            description="Empty response",
            response_template="",
        )

        context = AgentContext(
            github_client=mock_github_client,
            repo_name="owner/repo",
            pr_number=1,
            installation_id=12345,
        )

        response = await agent.handle(context)

        assert response.success is True
        assert response.message == ""

    @pytest.mark.asyncio
    async def test_multiline_template(self, mock_github_client: Mock) -> None:
        """Test with multiline template."""
        agent = SimpleAgent(
            name="MultilineAgent",
            description="Multiline response",
            response_template="""## Help for {repo_name}

PR Number: {pr_number}

Use /explain to get explanations.""",
        )

        context = AgentContext(
            github_client=mock_github_client,
            repo_name="test/repo",
            pr_number=99,
            installation_id=12345,
        )

        response = await agent.handle(context)

        assert response.success is True
        assert "## Help for test/repo" in response.message
        assert "PR Number: 99" in response.message
        assert "/explain" in response.message
