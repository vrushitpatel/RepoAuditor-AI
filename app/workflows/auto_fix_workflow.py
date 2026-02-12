"""Auto-Fix Workflow for /auto-fix command.

Uses review prompt to detect issues, then provides code fixes.
"""

import json
from langgraph.graph import StateGraph, END
from app.models.workflow_states import AutoFixState
from app.prompts.code_review_prompts import format_general_prompt, format_auto_fix_prompt
from app.utils.logger import setup_logger
from app.utils.decorators import rate_limited, log_execution

logger = setup_logger(__name__)


@rate_limited
@log_execution
async def detect_bugs_node(state: AutoFixState) -> AutoFixState:
    """Detect issues using review prompt, then provide fixes."""
    logger.info("Detecting issues with review prompt")

    try:
        diff = state["pr_data"].get("diff", "")
        gemini_client = state.get("gemini_client")

        if not gemini_client:
            logger.error("No Gemini client available")
            return {**state, "error": "No AI client available"}

        # Use auto-fix prompt that finds issues AND provides fixes
        prompt = format_auto_fix_prompt(diff)
        logger.info("Sending auto-fix prompt to AI")

        response = await gemini_client.generate_async(prompt)
        logger.info(f"Received response: {len(response)} characters")

        # Parse JSON response
        try:
            result = json.loads(response)
            findings = result.get("findings", [])
            logger.info(f"Found {len(findings)} issues with fixes")

            # Convert findings to bug format with fixes already included
            bugs = []
            for finding in findings:
                bug = {
                    "id": f"issue_{finding['type']}_{finding['location']['line_start']}",
                    "type": finding["type"],
                    "severity": finding["severity"],
                    "title": finding["title"],
                    "description": finding["description"],
                    "file": finding["location"]["file_path"],
                    "line_start": finding["location"]["line_start"],
                    "line_end": finding["location"].get("line_end", finding["location"]["line_start"]),
                    "code_snippet": finding["location"]["code_snippet"],
                    "recommendation": finding["recommendation"],
                    "fix_explanation": finding.get("fix_explanation", ""),
                    "original_code": finding.get("original_code", ""),
                    "fixed_code": finding.get("fixed_code", ""),
                    "references": finding.get("references", []),
                }
                bugs.append(bug)

            return {
                **state,
                "detected_bugs": bugs,
                "bugs_detected": True,
                "current_step": "bugs_detected",
            }

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON response: {e}")
            logger.error(f"Response: {response[:500]}")
            return {**state, "error": f"Failed to parse AI response: {str(e)}"}

    except Exception as e:
        logger.error(f"Bug detection failed: {e}", exc_info=True)
        return {**state, "error": str(e)}


@log_execution
async def generate_fixes_node(state: AutoFixState) -> AutoFixState:
    """Format the output with fixes already included from detection."""
    logger.info("Formatting fixes")

    try:
        bugs = state["detected_bugs"]

        if not bugs:
            agent_result = """## 🔧 Auto-Fix Analysis

✅ No issues found in the code!

🤖 Powered by RepoAuditor AI
"""
            return {
                **state,
                "fixes": [],
                "fixes_generated": True,
                "agent_result": agent_result,
                "current_step": "complete",
            }

        # Format the output
        agent_result = f"""## 🔧 Auto-Fix: Issues & Solutions

Found **{len(bugs)} issue(s)** with suggested fixes:

"""

        for i, bug in enumerate(bugs, 1):
            severity_emoji = {
                "CRITICAL": "🚨",
                "HIGH": "⚠️",
                "MEDIUM": "⚡",
                "LOW": "💡"
            }.get(bug["severity"], "📌")

            agent_result += f"""### {severity_emoji} {i}. {bug['title']} ({bug['severity']})

**Location:** `{bug['file']}:{bug['line_start']}`

**Issue:**
{bug['description']}

**Current Code:**
```python
{bug['code_snippet']}
```

**Recommended Fix:**
{bug['recommendation']}

"""
            if bug.get('fixed_code'):
                agent_result += f"""**Fixed Code:**
```python
{bug['fixed_code']}
```

"""
            if bug.get('fix_explanation'):
                agent_result += f"""**Explanation:**
{bug['fix_explanation']}

"""
            agent_result += "---\n\n"

        agent_result += """
🤖 Powered by RepoAuditor AI
"""

        return {
            **state,
            "fixes": bugs,  # Fixes are already in bugs
            "fixes_generated": True,
            "agent_result": agent_result,
            "current_step": "complete",
        }
    except Exception as e:
        logger.error(f"Fix formatting failed: {e}", exc_info=True)
        return {**state, "error": str(e)}




def create_auto_fix_workflow() -> StateGraph:
    """Create auto-fix workflow - detects issues and provides fixes."""
    graph = StateGraph(AutoFixState)

    graph.add_node("detect_bugs", detect_bugs_node)
    graph.add_node("generate_fixes", generate_fixes_node)

    graph.set_entry_point("detect_bugs")
    graph.add_edge("detect_bugs", "generate_fixes")
    graph.add_edge("generate_fixes", END)

    return graph.compile()


_workflow_instance = None


def get_auto_fix_workflow() -> StateGraph:
    """Get workflow instance."""
    global _workflow_instance
    if _workflow_instance is None:
        _workflow_instance = create_auto_fix_workflow()
    return _workflow_instance
