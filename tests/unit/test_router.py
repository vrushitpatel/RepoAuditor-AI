"""Unit tests for command router."""

import pytest
from typing import Dict, Any
from unittest.mock import Mock, AsyncMock, patch

from app.commands.router import CommandRouter
from app.agents.base_agent import BaseAgent, AgentContext, AgentResponse


class MockAgent(BaseAgent):
    """Mock agent for testing."""

    def __init__(self, name: str = "MockAgent", description: str = "Mock agent description"):
        super().__init__(name, description)
        self.handled_contexts: list[AgentContext] = []
        self.response = AgentResponse(success=True, message="Mock response")

    async def handle(self, context: AgentContext) -> AgentResponse:
        """Store context and return configured response."""
        self.handled_contexts.append(context)
        return self.response

    def set_response(self, response: AgentResponse) -> None:
        """Configure the response to return."""
        self.response = response


class FailingMockAgent(BaseAgent):
    """Mock agent that always fails."""

    def __init__(self):
        super().__init__("FailingAgent", "Always fails")

    async def handle(self, context: AgentContext) -> AgentResponse:
        """Always raise an exception."""
        raise ValueError("Intentional failure for testing")


class TestCommandRouterRegistration:
    """Tests for CommandRouter.register method."""

    def test_register_agent(self, mock_github_client: Mock) -> None:
        """Test that agents are registered correctly."""
        router = CommandRouter(mock_github_client)
        agent = MockAgent("ExplainAgent", "Explains code")

        router.register("explain", agent)

        assert "explain" in router.agents
        assert router.agents["explain"] == agent

    def test_register_normalizes_command_lowercase(self, mock_github_client: Mock) -> None:
        """Test that command names are normalized to lowercase."""
        router = CommandRouter(mock_github_client)
        agent = MockAgent()

        router.register("EXPLAIN", agent)

        assert "explain" in router.agents
        assert "EXPLAIN" not in router.agents

    def test_register_normalizes_command_strips_slash(self, mock_github_client: Mock) -> None:
        """Test that leading slash is stripped from command."""
        router = CommandRouter(mock_github_client)
        agent = MockAgent()

        router.register("/explain", agent)

        assert "explain" in router.agents
        assert "/explain" not in router.agents

    def test_register_multiple_agents(self, mock_github_client: Mock) -> None:
        """Test registering multiple agents."""
        router = CommandRouter(mock_github_client)
        explain_agent = MockAgent("ExplainAgent", "Explains")
        review_agent = MockAgent("ReviewAgent", "Reviews")
        help_agent = MockAgent("HelpAgent", "Shows help")

        router.register("explain", explain_agent)
        router.register("review", review_agent)
        router.register("help", help_agent)

        assert len(router.agents) == 3
        assert router.agents["explain"] == explain_agent
        assert router.agents["review"] == review_agent
        assert router.agents["help"] == help_agent

    def test_register_creates_pattern(self, mock_github_client: Mock) -> None:
        """Test that registration creates a matching pattern."""
        router = CommandRouter(mock_github_client)
        agent = MockAgent()

        router.register("explain", agent)

        # Should have one pattern
        assert len(router.patterns) == 1

    def test_register_with_custom_pattern(self, mock_github_client: Mock) -> None:
        """Test registration with custom regex pattern."""
        router = CommandRouter(mock_github_client)
        agent = MockAgent()

        router.register("test", agent, pattern=r"^/?test\s+all\b")

        # Verify custom pattern matches
        assert router.match_command("/test all files") is not None
        assert router.match_command("/test") is None  # Should not match without 'all'


class TestCommandRouterMatching:
    """Tests for CommandRouter.match_command method."""

    @pytest.fixture
    def router_with_commands(self, mock_github_client: Mock) -> CommandRouter:
        """Create router with several registered commands."""
        router = CommandRouter(mock_github_client)
        router.register("explain", MockAgent("ExplainAgent", "Explains code"))
        router.register("review", MockAgent("ReviewAgent", "Reviews code"))
        router.register("help", MockAgent("HelpAgent", "Shows help"))
        router.register("generate-ci", MockAgent("CICDAgent", "Generates CI"))
        return router

    def test_match_with_slash(self, router_with_commands: CommandRouter) -> None:
        """Test matching command with slash prefix."""
        result = router_with_commands.match_command("/explain app/main.py")

        assert result is not None
        command, args = result
        assert command == "explain"
        assert args == "app/main.py"

    def test_match_without_slash(self, router_with_commands: CommandRouter) -> None:
        """Test matching command without slash prefix."""
        result = router_with_commands.match_command("explain app/main.py")

        assert result is not None
        command, args = result
        assert command == "explain"
        assert args == "app/main.py"

    def test_match_case_insensitive(self, router_with_commands: CommandRouter) -> None:
        """Test that matching is case insensitive."""
        result = router_with_commands.match_command("/EXPLAIN")

        assert result is not None
        assert result[0] == "explain"

    def test_match_with_no_args(self, router_with_commands: CommandRouter) -> None:
        """Test matching command with no arguments."""
        result = router_with_commands.match_command("/help")

        assert result is not None
        command, args = result
        assert command == "help"
        assert args == ""

    def test_match_returns_none_for_unknown(self, router_with_commands: CommandRouter) -> None:
        """Test that unknown commands return None."""
        result = router_with_commands.match_command("/unknown")

        assert result is None

    def test_match_with_hyphenated_command(self, router_with_commands: CommandRouter) -> None:
        """Test matching command with hyphen."""
        result = router_with_commands.match_command("/generate-ci all")

        assert result is not None
        command, args = result
        assert command == "generate-ci"
        assert args == "all"

    def test_match_with_multiword_args(self, router_with_commands: CommandRouter) -> None:
        """Test matching with multi-word arguments."""
        result = router_with_commands.match_command("/explain src/main.py:MyClass.method")

        assert result is not None
        command, args = result
        assert command == "explain"
        assert args == "src/main.py:MyClass.method"

    def test_match_strips_whitespace(self, router_with_commands: CommandRouter) -> None:
        """Test that input is stripped of whitespace."""
        result = router_with_commands.match_command("  /explain  file.py  ")

        assert result is not None
        command, args = result
        assert command == "explain"
        assert args == "file.py"

    def test_match_empty_string(self, router_with_commands: CommandRouter) -> None:
        """Test matching empty string returns None."""
        result = router_with_commands.match_command("")

        assert result is None

    def test_match_only_slash(self, router_with_commands: CommandRouter) -> None:
        """Test matching just a slash returns None."""
        result = router_with_commands.match_command("/")

        assert result is None


class TestCommandRouterHelpers:
    """Tests for CommandRouter helper methods."""

    def test_list_commands(self, mock_github_client: Mock) -> None:
        """Test listing all registered commands."""
        router = CommandRouter(mock_github_client)
        router.register("explain", MockAgent("ExplainAgent", "Explains code"))
        router.register("review", MockAgent("ReviewAgent", "Reviews code"))

        commands = router.list_commands()

        assert "explain" in commands
        assert "review" in commands
        assert commands["explain"] == "Explains code"
        assert commands["review"] == "Reviews code"

    def test_list_commands_empty(self, mock_github_client: Mock) -> None:
        """Test listing commands when none registered."""
        router = CommandRouter(mock_github_client)

        commands = router.list_commands()

        assert commands == {}

    def test_get_agent(self, mock_github_client: Mock) -> None:
        """Test getting agent by command name."""
        router = CommandRouter(mock_github_client)
        agent = MockAgent("ExplainAgent", "Explains")
        router.register("explain", agent)

        result = router.get_agent("explain")

        assert result == agent

    def test_get_agent_with_slash(self, mock_github_client: Mock) -> None:
        """Test getting agent with slash prefix."""
        router = CommandRouter(mock_github_client)
        agent = MockAgent()
        router.register("explain", agent)

        result = router.get_agent("/explain")

        assert result == agent

    def test_get_agent_case_insensitive(self, mock_github_client: Mock) -> None:
        """Test getting agent is case insensitive."""
        router = CommandRouter(mock_github_client)
        agent = MockAgent()
        router.register("explain", agent)

        result = router.get_agent("EXPLAIN")

        assert result == agent

    def test_get_agent_unknown(self, mock_github_client: Mock) -> None:
        """Test getting unknown agent returns None."""
        router = CommandRouter(mock_github_client)

        result = router.get_agent("unknown")

        assert result is None


class TestCommandRouterMetadata:
    """Tests for metadata footer functionality."""

    def test_add_metadata_footer_no_ai(self, mock_github_client: Mock) -> None:
        """Test footer without AI metadata."""
        router = CommandRouter(mock_github_client)
        message = "Response content"
        metadata: Dict[str, Any] = {}

        result = router._add_metadata_footer(message, metadata, 1.5)

        assert "Response content" in result
        assert "Processing time" in result
        assert "Generation Metadata" not in result

    def test_add_metadata_footer_with_ai(self, mock_github_client: Mock) -> None:
        """Test footer with AI metadata."""
        router = CommandRouter(mock_github_client)
        message = "Response content"
        metadata = {
            "tokens_used": 150,
            "cost_usd": 0.0015,
            "model_name": "gemini-2.5-flash",
        }

        result = router._add_metadata_footer(message, metadata, 2.5)

        assert "Response content" in result
        assert "Generation Metadata" in result
        assert "gemini-2.5-flash" in result
        assert "150" in result

    def test_add_metadata_footer_skips_existing(self, mock_github_client: Mock) -> None:
        """Test that existing metadata section is not duplicated."""
        router = CommandRouter(mock_github_client)
        message = "Response\n\n---\n📊 Generation Metadata\n..."
        metadata = {"tokens_used": 100}

        result = router._add_metadata_footer(message, metadata, 1.0)

        # Should return unchanged
        assert result == message


class TestCommandRouterInitialization:
    """Tests for CommandRouter initialization."""

    def test_init_with_github_client(self, mock_github_client: Mock) -> None:
        """Test initialization with just GitHub client."""
        router = CommandRouter(mock_github_client)

        assert router.github_client == mock_github_client
        assert router.gemini_client is None
        assert router.agents == {}
        assert router.patterns == {}

    def test_init_with_both_clients(
        self, mock_github_client: Mock, mock_gemini_client: Mock
    ) -> None:
        """Test initialization with both clients."""
        router = CommandRouter(mock_github_client, mock_gemini_client)

        assert router.github_client == mock_github_client
        assert router.gemini_client == mock_gemini_client


class TestCommandRouterExecution:
    """Tests for command execution via route method."""

    @pytest.fixture
    def mock_event(self, mock_issue_comment_event: Dict[str, Any]) -> Mock:
        """Create a mock IssueCommentEvent."""
        event = Mock()
        event.comment = Mock()
        event.comment.body = "/explain app/main.py"
        event.comment.user = Mock()
        event.comment.user.login = "testuser"
        event.comment.id = 12345
        event.issue = Mock()
        event.issue.number = 1
        event.repository = Mock()
        event.repository.full_name = "owner/repo"
        event.installation = Mock()
        event.installation.id = 123456
        return event

    @pytest.mark.asyncio
    async def test_route_calls_agent(
        self, mock_github_client: Mock, mock_event: Mock
    ) -> None:
        """Test that routing executes the correct agent."""
        router = CommandRouter(mock_github_client)
        agent = MockAgent()
        router.register("explain", agent)

        # Mock GitHub client's post_pr_comment
        mock_github_client.post_pr_comment = Mock()

        result = await router.route(mock_event)

        assert result is True
        assert len(agent.handled_contexts) == 1
        assert agent.handled_contexts[0].command == "explain"
        assert agent.handled_contexts[0].command_args == "app/main.py"

    @pytest.mark.asyncio
    async def test_route_unknown_command_returns_false(
        self, mock_github_client: Mock, mock_event: Mock
    ) -> None:
        """Test that unknown commands return False."""
        router = CommandRouter(mock_github_client)
        mock_event.comment.body = "/unknown"

        mock_github_client.post_pr_comment = Mock()

        result = await router.route(mock_event)

        assert result is False
        # Should have posted error message
        mock_github_client.post_pr_comment.assert_called_once()
        call_args = mock_github_client.post_pr_comment.call_args
        assert "Unknown Command" in call_args[1]["body"]

    @pytest.mark.asyncio
    async def test_route_handles_agent_failure(
        self, mock_github_client: Mock, mock_event: Mock
    ) -> None:
        """Test that agent exceptions are handled gracefully."""
        router = CommandRouter(mock_github_client)
        agent = FailingMockAgent()
        router.register("explain", agent)

        mock_github_client.post_pr_comment = Mock()

        result = await router.route(mock_event)

        assert result is False
        # Should have posted error message
        mock_github_client.post_pr_comment.assert_called_once()
        call_args = mock_github_client.post_pr_comment.call_args
        assert "Command Failed" in call_args[1]["body"]

    @pytest.mark.asyncio
    async def test_route_creates_correct_context(
        self, mock_github_client: Mock, mock_event: Mock
    ) -> None:
        """Test that agent receives correct context."""
        router = CommandRouter(mock_github_client)
        agent = MockAgent()
        router.register("explain", agent)

        mock_github_client.post_pr_comment = Mock()
        mock_github_client.get_pr_details = Mock(
            return_value={
                "title": "Test PR",
                "body": "Description",
                "author": "prauthor",
                "head_sha": "abc123",
                "base_sha": "def456",
            }
        )

        await router.route(mock_event)

        context = agent.handled_contexts[0]
        assert context.repo_name == "owner/repo"
        assert context.pr_number == 1
        assert context.installation_id == 123456
        assert context.command == "explain"
        assert context.command_args == "app/main.py"
        assert context.commenter == "testuser"
        assert context.comment_id == 12345
        assert context.pr_title == "Test PR"

    @pytest.mark.asyncio
    async def test_route_posts_response(
        self, mock_github_client: Mock, mock_event: Mock
    ) -> None:
        """Test that response is posted to GitHub."""
        router = CommandRouter(mock_github_client)
        agent = MockAgent()
        agent.set_response(
            AgentResponse(success=True, message="Explanation complete!")
        )
        router.register("explain", agent)

        mock_github_client.post_pr_comment = Mock()

        await router.route(mock_event)

        mock_github_client.post_pr_comment.assert_called_once()
        call_args = mock_github_client.post_pr_comment.call_args
        assert "Explanation complete!" in call_args[1]["body"]
        assert call_args[1]["repo_name"] == "owner/repo"
        assert call_args[1]["pr_number"] == 1
