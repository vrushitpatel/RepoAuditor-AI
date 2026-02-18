"""Help agent for displaying available commands."""

from app.agents.base_agent import BaseAgent, AgentContext, AgentResponse


class HelpAgent(BaseAgent):
    """Agent that displays help information about available commands."""

    def __init__(self):
        """Initialize help agent."""
        super().__init__(
            name="HelpAgent",
            description="Provides help information about available commands",
        )

    async def handle(self, context: AgentContext) -> AgentResponse:
        """
        Display help information.

        Args:
            context: Agent context

        Returns:
            AgentResponse with help message
        """
        self.log_start(context)

        try:
            help_message = self._generate_help_message()
            self.log_success(context)

            return AgentResponse(
                success=True,
                message=help_message,
                metadata={"command_count": 9},  # 9 commands total
            )

        except Exception as e:
            self.log_error(context, e)
            return self.create_error_response(e)

    def _generate_help_message(self) -> str:
        """Generate the help message with all available commands."""
        return """RepoAuditor AI - Available Commands

USAGE:
  /<command> [arguments]

COMMANDS:
  /help                       Show this help message

  /ask <question>             Ask any question about this PR's changes
                             Examples: /ask Does this affect auth?
                                      /ask What breaks if I revert this?
                                      /ask Is the new cache thread-safe?

  /explain [file[:target]]    Explain PR changes or specific code
                             No args: Explains entire PR diff
                             Examples: /explain
                                      /explain app/main.py
                                      /explain app/main.py:function_name

  /review                     Review code for potential errors and issues
                             Does NOT create JIRA tickets automatically

  /generate-ci [type]         Generate CI/CD workflow configuration
                             Types: all, test, lint, build, deploy

  /auto-fix                   Find ALL issues and get a concrete fix for each one
                             Covers: security, bugs, logic errors, performance,
                             and best practices — same scope as /review but with fixes

  /fix-security-issues        Scan PR for security vulnerabilities and get concrete fixes
                             Finds: SQL injection, XSS, hardcoded secrets, command
                             injection, path traversal, weak crypto, and more

  /jira                       Create individual JIRA tickets for each review finding
  /jira-all                   Create one JIRA ticket with all review findings

RATE LIMITS:
  Per user:       5 commands/hour
  Per PR:         10 commands total
  Per repository: 50 commands/day

For detailed documentation, visit: docs/Testing_Github.md

Powered by Google Gemini AI
"""