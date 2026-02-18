"""Handler for /fix-security-issues command.

Fetches the PR diff, runs a security-focused prompt that identifies
vulnerabilities AND provides concrete code fixes, then posts the result
back to the PR. No caching or storage — every run is a fresh analysis.
"""

from app.agents.base_agent import BaseAgent, AgentContext, AgentResponse
from app.integrations.gemini_client import GeminiClient
from app.prompts.code_review_prompts import (
    SECURITY_FIX_SYSTEM_PROMPT,
    format_security_fix_prompt,
)

# Truncate diff at ~15 000 chars to stay within token limits
_MAX_DIFF_CHARS = 15_000


class SecurityFixHandler(BaseAgent):
    """Analyzes a PR for security vulnerabilities and returns concrete fixes."""

    def __init__(self) -> None:
        super().__init__(
            name="SecurityFixHandler",
            description="Scans PR diff for security issues and provides concrete fixes",
        )

    async def handle(self, context: AgentContext) -> AgentResponse:
        """
        Handle /fix-security-issues command.

        Flow:
          1. Fetch PR diff from GitHub
          2. Build security-fix prompt with the diff
          3. Send to Gemini (generate_text with custom system prompt)
          4. Return formatted Markdown response

        Args:
            context: Agent context with GitHub/Gemini clients and PR details

        Returns:
            AgentResponse with security findings and fixes in Markdown
        """
        self.log_start(context)

        try:
            # Ensure a Gemini client is available
            if context.gemini_client is None:
                context.gemini_client = GeminiClient(use_flash=True)

            # 1. Fetch PR diff
            self.logger.info(
                f"Fetching diff for {context.repo_name}#{context.pr_number}"
            )
            pr_diff = context.github_client.get_pr_diff(
                repo_name=context.repo_name,
                pr_number=context.pr_number,
                installation_id=context.installation_id,
            )

            if not pr_diff or not pr_diff.strip():
                return AgentResponse(
                    success=True,
                    message=(
                        "## 🔒 Security Fix Analysis\n\n"
                        "No code changes were found in this PR to analyze."
                    ),
                    metadata={},
                )

            # Truncate to avoid exceeding model context limits
            if len(pr_diff) > _MAX_DIFF_CHARS:
                self.logger.warning(
                    f"Diff truncated from {len(pr_diff)} to {_MAX_DIFF_CHARS} chars"
                )
                pr_diff = pr_diff[:_MAX_DIFF_CHARS] + "\n\n... (diff truncated)"

            # 2. Build prompt
            prompt = format_security_fix_prompt(pr_diff)

            # 3. Call Gemini — plain text generation, no JSON parsing needed
            self.logger.info("Running security fix analysis via Gemini")
            response = await context.gemini_client.generate_text(
                prompt=prompt,
                system_message=SECURITY_FIX_SYSTEM_PROMPT,
            )

            # 4. Wrap in a clean header/footer
            message = (
                "## 🔒 Security Fix Analysis\n\n"
                f"{response.explanation}\n\n"
                "---\n"
                "*Powered by RepoAuditor AI · "
                "Use `/review` for a full comprehensive review*"
            )

            metadata = {
                "tokens_used": response.tokens_used,
                "cost_usd": response.cost_usd,
                "model_name": context.gemini_client.model_config.model_name,
            }

            self.log_success(context, metadata)
            return AgentResponse(success=True, message=message, metadata=metadata)

        except Exception as e:
            self.log_error(context, e)
            return self.create_error_response(e)
