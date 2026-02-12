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
                metadata={"command_count": 7},  # Updated command count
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
  /explain [file[:target]]    Explain code changes or specific files/functions
                             Examples: /explain
                                      /explain app/main.py
                                      /explain app/main.py:health

  /review                     Review code for potential errors and issues (no fixes)
  /auto-fix                   Detect all issues and provide complete code fixes
  /fix-security-issues        Detect security issues and provide code fixes

  /generate-ci [type]         Generate CI/CD workflow configuration
                             Types: all, test, lint, build, deploy

RATE LIMITS:
  Per user:       5 commands/hour
  Per PR:         10 commands total
  Per repository: 50 commands/day

For detailed documentation, visit: docs/Testing_Github.md
Report issues: https://github.com/your-repo/issues

Powered by LangGraph + Google Gemini AI
"""

# **`/auto-fix`** - Automated bug detection and fixing
# - 🐛 Detects bugs using pattern matching + AI
# - 🔧 Generates fixes for each bug
# - 🧪 Generates test cases for fixes
# - 📝 Creates PR with fixes AND tests

# **`/optimize`** - Code optimization workflow
# - 🌐 Detects primary language
# - 💄 Applies formatter (black, prettier, etc.)
# - 🔍 Applies linter (ruff, eslint, etc.)
# - ✅ Runs tests
# - ⏪ Rolls back if tests fail

# **`/incremental-review`** - Smart incremental reviews
# - 💾 Tracks previously reviewed files
# - 🆕 Only reviews new/changed files
# - 📝 Remembers previous feedback
# - ⚡ Faster reviews on subsequent commits