"""Handler for /ask <question> command.

Lets a developer ask any free-form question about the PR changes.
The AI answers using only the PR diff and metadata as context —
it never guesses about code it hasn't seen.

Usage:
    /ask Does this PR affect authentication?
    /ask What happens if the DB connection fails in these changes?
    /ask Is the new caching layer thread-safe?
    /ask Which files would I need to revert to undo this feature?
"""

from app.agents.base_agent import BaseAgent, AgentContext, AgentResponse
from app.integrations.gemini_client import GeminiClient

_MAX_DIFF_CHARS = 12_000  # leave room for metadata + question in the context window

_SYSTEM_PROMPT = """\
You are a focused pull request assistant. A developer has asked a question about \
a specific PR and you must answer it using ONLY the diff and PR details provided.

Rules you must follow:
- Answer ONLY from the diff and PR context given. If the answer is not visible in \
the diff, say so plainly — do not speculate or infer from general knowledge.
- Be SHORT and DIRECT. Simple questions get 1–3 sentences. \
Complex questions get a tight bullet list.
- No preamble ("Great question!", "Based on the diff..."). Start with the answer.
- No closing summary or suggestions unless the user asked for them.
- Use inline code formatting (`like_this`) for file names, functions, and variables.\
"""


def _build_prompt(
    repo_name: str,
    pr_number: int,
    pr_title: str,
    pr_description: str,
    pr_author: str,
    head_ref: str,
    base_ref: str,
    additions: int,
    deletions: int,
    changed_files: int,
    files: list,
    diff: str,
    question: str,
) -> str:
    """Build the context-rich prompt for the ask command."""

    # Compact file list: status + filename
    file_lines = []
    for f in files:
        status_icon = {"added": "➕", "removed": "➖", "modified": "✏️", "renamed": "🔀"}.get(
            f.get("status", "modified"), "•"
        )
        file_lines.append(f"  {status_icon} {f['filename']}")
    file_list = "\n".join(file_lines) if file_lines else "  (no files listed)"

    description_block = pr_description.strip() if pr_description.strip() else "(no description provided)"

    # Truncate diff with a clear marker so the AI knows it was cut
    diff_block = diff
    if len(diff) > _MAX_DIFF_CHARS:
        diff_block = diff[:_MAX_DIFF_CHARS] + "\n\n... [diff truncated — showing first portion only]"

    return f"""\
## Context

**Repository:** `{repo_name}`
**PR #{pr_number}:** {pr_title}
**Author:** {pr_author} | **Branch:** `{head_ref}` → `{base_ref}`
**Stats:** +{additions} additions, -{deletions} deletions, {changed_files} file(s) changed

### Files Changed
{file_list}

### PR Description
{description_block}

### Code Diff
```diff
{diff_block}
```

---
**Question:** {question}"""


class AskHandler(BaseAgent):
    """Answers free-form questions about a PR using the diff as context."""

    def __init__(self) -> None:
        super().__init__(
            name="AskHandler",
            description="Answers a question about the PR using the diff and metadata as context",
        )

    async def handle(self, context: AgentContext) -> AgentResponse:
        """
        Handle /ask <question> command.

        Flow:
          1. Validate a question was provided
          2. Fetch PR details (metadata + file list) and diff in parallel context
          3. Build a context-rich prompt
          4. Call Gemini with a strict "be brief" system prompt
          5. Return the answer

        Args:
            context: Agent context

        Returns:
            AgentResponse with a short, direct answer
        """
        self.log_start(context)

        try:
            question = context.command_args.strip() if context.command_args else ""

            if not question:
                return AgentResponse(
                    success=False,
                    message=(
                        "## ❓ Ask\n\n"
                        "Please include a question. Examples:\n\n"
                        "```\n"
                        "/ask Does this PR affect authentication?\n"
                        "/ask What happens if the DB connection fails here?\n"
                        "/ask Is the new cache thread-safe?\n"
                        "```"
                    ),
                    metadata={},
                )

            # Ensure Gemini client
            if context.gemini_client is None:
                context.gemini_client = GeminiClient(use_flash=True)

            # 1. Fetch PR details (gives us metadata + per-file stats)
            self.logger.info(f"Fetching PR details for {context.repo_name}#{context.pr_number}")
            pr_details = context.github_client.get_pr_details(
                repo_name=context.repo_name,
                pr_number=context.pr_number,
                installation_id=context.installation_id,
            )

            # 2. Fetch the full diff
            self.logger.info(f"Fetching diff for {context.repo_name}#{context.pr_number}")
            pr_diff = context.github_client.get_pr_diff(
                repo_name=context.repo_name,
                pr_number=context.pr_number,
                installation_id=context.installation_id,
            )

            if not pr_diff or not pr_diff.strip():
                return AgentResponse(
                    success=True,
                    message="## ❓ Ask\n\nThis PR has no code changes to reason about.",
                    metadata={},
                )

            # 3. Build prompt
            prompt = _build_prompt(
                repo_name=context.repo_name,
                pr_number=context.pr_number,
                pr_title=pr_details.get("title", context.pr_title),
                pr_description=pr_details.get("body", context.pr_description),
                pr_author=pr_details.get("author", context.pr_author),
                head_ref=pr_details.get("head_ref", ""),
                base_ref=pr_details.get("base_ref", ""),
                additions=pr_details.get("additions", 0),
                deletions=pr_details.get("deletions", 0),
                changed_files=pr_details.get("changed_files", 0),
                files=pr_details.get("files", []),
                diff=pr_diff,
                question=question,
            )

            # 4. Call Gemini
            self.logger.info(f"Answering question: {question[:80]}")
            response = await context.gemini_client.generate_text(
                prompt=prompt,
                system_message=_SYSTEM_PROMPT,
            )

            # 5. Format response
            message = (
                f"## ❓ {question}\n\n"
                f"{response.explanation.strip()}"
            )

            metadata = {
                "question": question,
                "tokens_used": response.tokens_used,
                "cost_usd": response.cost_usd,
                "model_name": context.gemini_client.model_config.model_name,
            }

            self.log_success(context, metadata)
            return AgentResponse(success=True, message=message, metadata=metadata)

        except Exception as e:
            self.log_error(context, e)
            return self.create_error_response(e)
