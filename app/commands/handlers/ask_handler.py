"""Handler for /ask <question> command.

Lets a developer ask any free-form question about the PR changes.

Context the AI receives:
  - PR metadata (title, author, branch, stats)
  - Cached review findings from the last /review run (numbered #1, #2 ...)
  - Per-file code patches — files mentioned in the question are shown first
    and given a larger budget so they are never truncated out

Usage:
    /ask Does this PR affect authentication?
    /ask How to resolve Issue #20 - Insecure Use of eval()?
    /ask What are the errors in the test_security.py file?
    /ask What breaks if I revert this?
"""

from app.agents.base_agent import BaseAgent, AgentContext, AgentResponse
from app.integrations.gemini_client import GeminiClient

# Character budgets
_PRIORITY_FILE_BUDGET = 6_000   # chars for a file explicitly mentioned in the question
_OTHER_FILE_BUDGET    = 1_500   # chars per remaining file
_TOTAL_PATCH_BUDGET   = 16_000  # hard cap on all patch content combined

_SYSTEM_PROMPT = """\
You are a focused pull request assistant. A developer has asked a question about a \
specific PR. Answer using the diff, review findings, and PR details provided below.

Rules:
- If numbered review findings are listed, use them to answer questions about specific \
issues (e.g. "Issue #20" or "the XSS finding").
- Answer ONLY from the context provided. If something is genuinely not visible, say so \
in one sentence — do not speculate.
- Be SHORT and DIRECT. Simple questions: 1–3 sentences. \
Complex questions: a tight bullet list or a short code block.
- No preamble ("Great question!", "Based on the diff..."). Start with the answer.
- No closing summary unless the user asked for one.
- Use inline code formatting (`like_this`) for file names, functions, and variables.\
"""


# ── Helpers ──────────────────────────────────────────────────────────────────

def _files_mentioned_in_question(question: str, files: list) -> list[str]:
    """Return filenames (or their basenames) that appear in the question."""
    q_lower = question.lower()
    mentioned = []
    for f in files:
        name = f.get("filename", "")
        # match full path OR just the basename
        basename = name.split("/")[-1].split("\\")[-1]
        if name.lower() in q_lower or basename.lower() in q_lower:
            mentioned.append(name)
    return mentioned


def _build_patch_section(files: list, question: str) -> str:
    """
    Build the code diff section from per-file patches.

    Files mentioned in the question are placed first and given a larger
    character budget. All other files share the remaining budget.
    """
    priority_names = set(_files_mentioned_in_question(question, files))

    priority_files = [f for f in files if f.get("filename") in priority_names]
    other_files    = [f for f in files if f.get("filename") not in priority_names]

    sections = []
    total_used = 0

    status_icon = {"added": "➕", "removed": "➖", "modified": "✏️", "renamed": "🔀"}

    def _add_file(f: dict, budget: int) -> None:
        nonlocal total_used
        if total_used >= _TOTAL_PATCH_BUDGET:
            return
        patch = f.get("patch") or ""
        name  = f.get("filename", "?")
        icon  = status_icon.get(f.get("status", "modified"), "•")
        remaining = min(budget, _TOTAL_PATCH_BUDGET - total_used)
        if len(patch) > remaining:
            patch = patch[:remaining] + "\n... [file patch truncated]"
        sections.append(f"#### {icon} `{name}`\n```diff\n{patch}\n```" if patch
                        else f"#### {icon} `{name}` *(no patch available)*")
        total_used += len(patch)

    for f in priority_files:
        _add_file(f, _PRIORITY_FILE_BUDGET)

    for f in other_files:
        _add_file(f, _OTHER_FILE_BUDGET)

    return "\n\n".join(sections) if sections else "(no patch content available)"


def _build_findings_section(repo_name: str, pr_number: int) -> str:
    """
    Load cached review findings and format them as a numbered list.
    Returns an empty string if no findings are cached yet.
    """
    try:
        from app.utils.finding_cache import get_finding_cache
        cache   = get_finding_cache()
        findings = cache.get_findings(repo_name, pr_number)
        if not findings:
            return ""

        lines = ["### Review Findings (from last `/review` run)"]
        for i, f in enumerate(findings, start=1):
            sev      = f.severity if hasattr(f, "severity") else f.get("severity", "?")
            title    = f.title    if hasattr(f, "title")    else f.get("title", "?")
            file_ref = ""
            loc = f.location if hasattr(f, "location") else None
            if loc:
                fp  = loc.file_path  if hasattr(loc, "file_path")  else loc.get("file_path", "")
                ln  = loc.line_start if hasattr(loc, "line_start") else loc.get("line_start", "")
                file_ref = f" — `{fp}`:{ln}" if fp else ""
            lines.append(f"**#{i}** [{sev}] {title}{file_ref}")

        return "\n".join(lines)
    except Exception:
        return ""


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
    files: list,
    findings_section: str,
    question: str,
) -> str:
    file_list = "\n".join(
        "  {icon} {name}".format(
            icon={"added": "➕", "removed": "➖", "modified": "✏️", "renamed": "🔀"}.get(
                f.get("status", "modified"), "•"),
            name=f.get("filename", "?"),
        )
        for f in files
    ) or "  (no files listed)"

    description_block = (pr_description or "").strip() or "(no description provided)"
    patch_section     = _build_patch_section(files, question)

    findings_block = (
        f"\n{findings_section}\n" if findings_section else ""
    )

    return f"""\
## PR Context

**Repository:** `{repo_name}`
**PR #{pr_number}:** {pr_title}
**Author:** {pr_author} | **Branch:** `{head_ref}` → `{base_ref}`
**Stats:** +{additions} additions, -{deletions} deletions, {len(files)} file(s) changed

### Files in this PR
{file_list}

### PR Description
{description_block}
{findings_block}
### Code Changes
{patch_section}

---
**Question:** {question}"""


# ── Handler ───────────────────────────────────────────────────────────────────

class AskHandler(BaseAgent):
    """Answers free-form questions about a PR using the diff and findings as context."""

    def __init__(self) -> None:
        super().__init__(
            name="AskHandler",
            description="Answers a question about the PR using diff, metadata, and review findings",
        )

    async def handle(self, context: AgentContext) -> AgentResponse:
        """
        Handle /ask <question> command.

        Flow:
          1. Validate a question was provided
          2. Fetch PR details (metadata + per-file patches) — single API call
          3. Load cached review findings for this PR (if any)
          4. Build context: prioritise files mentioned in the question
          5. Call Gemini and return the answer
        """
        self.log_start(context)

        try:
            question = (context.command_args or "").strip()

            if not question:
                return AgentResponse(
                    success=False,
                    message=(
                        "## ❓ Ask\n\n"
                        "Please include a question. Examples:\n\n"
                        "```\n"
                        "/ask Does this PR affect authentication?\n"
                        "/ask How to resolve Issue #20 - Insecure Use of eval()?\n"
                        "/ask What are the errors in test_security.py?\n"
                        "```"
                    ),
                    metadata={},
                )

            if context.gemini_client is None:
                context.gemini_client = GeminiClient(use_flash=True)

            # 1. Single API call — gives metadata AND per-file patches
            self.logger.info(
                f"Fetching PR details for {context.repo_name}#{context.pr_number}"
            )
            pr_details = context.github_client.get_pr_details(
                repo_name=context.repo_name,
                pr_number=context.pr_number,
                installation_id=context.installation_id,
            )

            files = pr_details.get("files", [])
            if not files:
                return AgentResponse(
                    success=True,
                    message="## ❓ Ask\n\nThis PR has no code changes to reason about.",
                    metadata={},
                )

            # 2. Load cached findings (silent if none exist)
            findings_section = _build_findings_section(
                context.repo_name, context.pr_number
            )
            if findings_section:
                self.logger.info("Loaded cached review findings into context")

            # 3. Log which files are being prioritised
            priority = _files_mentioned_in_question(question, files)
            if priority:
                self.logger.info(f"Prioritising files in context: {priority}")

            # 4. Build prompt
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
                files=files,
                findings_section=findings_section,
                question=question,
            )

            # 5. Call Gemini
            self.logger.info(f"Answering: {question[:80]}")
            response = await context.gemini_client.generate_text(
                prompt=prompt,
                system_message=_SYSTEM_PROMPT,
            )

            message = f"## ❓ {question}\n\n{response.explanation.strip()}"

            metadata = {
                "question": question,
                "tokens_used": response.tokens_used,
                "cost_usd": response.cost_usd,
                "model_name": context.gemini_client.model_config.model_name,
                "priority_files": priority,
                "has_findings_context": bool(findings_section),
            }

            self.log_success(context, metadata)
            return AgentResponse(success=True, message=message, metadata=metadata)

        except Exception as e:
            self.log_error(context, e)
            return self.create_error_response(e)
