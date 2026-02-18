"""Handler for /auto-fix command.

Fetches the PR diff, runs a comprehensive prompt that finds ALL issues
(security, bugs, performance, best practices) and provides a concrete
code fix for each one. Same pattern as /fix-security-issues but
covers every issue category that /review checks.

No caching or storage — every run is a fresh analysis.
"""

from app.agents.base_agent import BaseAgent, AgentContext, AgentResponse
from app.integrations.gemini_client import GeminiClient
from app.prompts.code_review_prompts import (
    AUTO_FIX_SYSTEM_PROMPT,
    format_auto_fix_prompt,
)

_MAX_DIFF_CHARS = 15_000


class AutoFixHandler(BaseAgent):
    """Finds all issues in the PR diff and provides a concrete fix for each one."""

    def __init__(self) -> None:
        super().__init__(
            name="AutoFixHandler",
            description=(
                "Scans PR diff for ALL issues (security, bugs, performance, "
                "best practices) and provides a concrete code fix for each"
            ),
        )

    async def handle(self, context: AgentContext) -> AgentResponse:
        """
        Handle /auto-fix command.

        Flow:
          1. Fetch PR diff from GitHub
          2. Build the all-categories fix prompt with the diff
          3. Send to Gemini (generate_text with fix-focused system prompt)
          4. Return formatted Markdown with every issue and its fix

        Args:
            context: Agent context with GitHub/Gemini clients and PR details

        Returns:
            AgentResponse with all findings and fixes in Markdown
        """
        self.log_start(context)

        try:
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
                        "## 🔧 Auto-Fix Analysis\n\n"
                        "No code changes were found in this PR to analyze."
                    ),
                    metadata={},
                )

            if len(pr_diff) > _MAX_DIFF_CHARS:
                self.logger.warning(
                    f"Diff truncated from {len(pr_diff)} to {_MAX_DIFF_CHARS} chars"
                )
                pr_diff = pr_diff[:_MAX_DIFF_CHARS] + "\n\n... (diff truncated)"

            # 2. Build prompt
            prompt = format_auto_fix_prompt(pr_diff)

            # 3. Call Gemini
            self.logger.info("Running auto-fix analysis via Gemini")
            response = await context.gemini_client.generate_text(
                prompt=prompt,
                system_message=AUTO_FIX_SYSTEM_PROMPT,
            )

            # 4. Wrap in header/footer
            message = (
                "## 🔧 Auto-Fix Analysis\n\n"
                f"{response.explanation.strip()}\n\n"
                "---\n"
                "*Powered by RepoAuditor AI · "
                "Use `/fix-security-issues` for a dedicated security deep-dive*"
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
