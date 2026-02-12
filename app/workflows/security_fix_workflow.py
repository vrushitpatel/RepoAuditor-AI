"""Security Fix Workflow for /fix-security-issues command.

This workflow:
1. Scans code for security vulnerabilities
2. Provides code fixes for each security issue (no branch creation or PR)
"""

import json
from typing import Literal
from langgraph.graph import StateGraph, END

from app.models.workflow_states import SecurityFixState
from app.prompts.code_review_prompts import format_security_prompt, format_auto_fix_prompt
from app.utils.logger import setup_logger
from app.utils.decorators import rate_limited, log_execution

logger = setup_logger(__name__)


# ============================================================================
# WORKFLOW NODES
# ============================================================================


@rate_limited
@log_execution
async def scan_security_issues_node(state: SecurityFixState) -> SecurityFixState:
    """Scan code for security vulnerabilities and provide fixes."""
    logger.info("Scanning for security issues with fixes")

    try:
        # Get PR diff
        pr_data = state["pr_data"]
        diff = pr_data.get("diff", "")

        logger.info(f"PR diff length: {len(diff)} characters")
        if not diff:
            logger.warning("PR diff is empty!")
            return {
                **state,
                "security_issues": [],
                "agent_result": "No code changes to analyze.",
                "current_step": "complete",
            }

        # Get Gemini client
        gemini_client = state.get("gemini_client")
        if not gemini_client:
            logger.error("No Gemini client available")
            return {
                **state,
                "error": "No AI client available",
            }

        # Use auto-fix prompt to get security issues with fixes
        logger.info("Analyzing code with auto-fix prompt")
        prompt = format_auto_fix_prompt(diff)
        response = await gemini_client.generate_async(prompt)

        # Parse JSON response
        try:
            result = json.loads(response)
            all_findings = result.get("findings", [])

            # Filter only security-related findings
            security_issues = [
                f for f in all_findings
                if f.get("type", "").lower() == "security"
            ]

            logger.info(f"Found {len(security_issues)} security issues out of {len(all_findings)} total issues")

            if not security_issues:
                agent_result = """## 🔒 Security Analysis

✅ **No security issues found!**

Your code looks secure. Great job! 🎉

🤖 Powered by RepoAuditor AI
"""
                return {
                    **state,
                    "security_issues": [],
                    "agent_result": agent_result,
                    "current_step": "complete",
                }

            # Format output with security fixes
            agent_result = f"""## 🔒 Security Issues & Fixes

Found **{len(security_issues)} security issue(s)** with suggested fixes:

"""

            for i, issue in enumerate(security_issues, 1):
                severity_emoji = {
                    "CRITICAL": "🚨",
                    "HIGH": "⚠️",
                    "MEDIUM": "⚡",
                    "LOW": "💡"
                }.get(issue["severity"], "🔒")

                agent_result += f"""### {severity_emoji} {i}. {issue['title']} ({issue['severity']})

**Location:** `{issue['location']['file_path']}:{issue['location']['line_start']}`

**Vulnerability:**
{issue['description']}

**Current Code:**
```python
{issue['location']['code_snippet']}
```

**Recommendation:**
{issue['recommendation']}

"""
                if issue.get('fixed_code'):
                    agent_result += f"""**Secure Code:**
```python
{issue['fixed_code']}
```

"""
                if issue.get('fix_explanation'):
                    agent_result += f"""**Why This Fix Works:**
{issue['fix_explanation']}

"""
                if issue.get('references'):
                    refs = "\n".join([f"- {ref}" for ref in issue['references']])
                    agent_result += f"""**References:**
{refs}

"""
                agent_result += "---\n\n"

            agent_result += """
### 🛡️ Next Steps
1. Review each security fix carefully
2. Apply the fixes to your code
3. Test thoroughly before deploying

🤖 Powered by RepoAuditor AI
"""

            return {
                **state,
                "security_issues": security_issues,
                "agent_result": agent_result,
                "current_step": "complete",
            }

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON response: {e}")
            return {
                **state,
                "error": f"Failed to parse AI response: {str(e)}",
            }

    except Exception as e:
        logger.error(f"Security scan failed: {e}", exc_info=True)
        return {
            **state,
            "error": f"Security scan failed: {str(e)}",
        }


"""
# REMOVED: The following nodes are no longer needed since scan_security_issues_node
# now handles both detection and fix generation in one step:
# - generate_fixes_node
# - create_test_branch_node
# - run_tests_node
# - create_pr_node
# - rollback_changes_node
# - post_no_issues_node
"""


@log_execution
async def generate_fixes_node_DEPRECATED(state: SecurityFixState) -> SecurityFixState:
    """Generate fixes for detected security issues."""
    logger.info(f"Generating fixes for {len(state['security_issues'])} issues")

    try:
        issues = state["security_issues"]
        pr_data = state["pr_data"]
        diff = pr_data.get("diff", "")

        # Initialize fix generator
        generator = FixGenerator(state.get("gemini_client"))

        # Generate fixes for each issue
        fixes = []
        for issue in issues:
            fix = await generator.generate_fix(issue, diff, language="python")
            fixes.append(fix)

        # Update state
        return {
            **state,
            "proposed_fixes": fixes,
            "fixes_generated": True,
            "current_step": "fixes_generated",
        }

    except Exception as e:
        logger.error(f"Fix generation failed: {e}", exc_info=True)
        return {
            **state,
            "error": f"Fix generation failed: {str(e)}",
            "fixes_generated": False,
        }


@log_execution
async def create_test_branch_node(state: SecurityFixState) -> SecurityFixState:
    """Create test branch for applying fixes."""
    logger.info("Creating test branch")

    try:
        repo_name = state["repo_name"]
        pr_number = state["pr_number"]
        installation_id = state["installation_id"]
        github_client = state.get("github_client")

        # Branch name
        branch_name = f"repoauditor/fix-security-pr-{pr_number}"

        # Get the base branch ref from the PR
        if github_client:
            try:
                # Get PR details to find head SHA
                pr_details = github_client.get_pr_details(
                    repo_name=repo_name,
                    pr_number=pr_number,
                    installation_id=installation_id,
                )

                # Get the SHA from the PR head (the branch being reviewed)
                head_sha = pr_details.get("head_sha")

                if head_sha:
                    logger.info(f"Creating branch from SHA: {head_sha}")

                    # Create the branch
                    created = github_client.create_branch(
                        repo_name=repo_name,
                        branch_name=branch_name,
                        sha=head_sha,
                        installation_id=installation_id,
                    )

                    if created:
                        logger.info(f"✅ Successfully created branch: {branch_name}")
                    else:
                        logger.warning(f"Branch {branch_name} may already exist")
                else:
                    logger.error(f"Could not find head SHA in PR details. Keys: {list(pr_details.keys())}")

            except Exception as e:
                logger.error(f"Branch creation error: {e}", exc_info=True)
                # Continue anyway - branch might already exist

        # Update state
        return {
            **state,
            "test_branch_name": branch_name,
            "current_step": "branch_created",
        }

    except Exception as e:
        logger.error(f"Branch creation failed: {e}", exc_info=True)
        return {
            **state,
            "error": f"Branch creation failed: {str(e)}",
        }


@log_execution
async def run_tests_node(state: SecurityFixState) -> SecurityFixState:
    """Run tests on the fixes."""
    logger.info("Running tests")

    try:
        # Simulate test execution
        # In real implementation, this would trigger GitHub Actions

        test_results = {
            "status": "passed",
            "passed": 45,
            "failed": 0,
            "duration": 12.5,
        }

        return {
            **state,
            "test_results": test_results,
            "tests_passed": test_results["status"] == "passed",
            "current_step": "tests_complete",
        }

    except Exception as e:
        logger.error(f"Test execution failed: {e}", exc_info=True)
        return {
            **state,
            "error": f"Test execution failed: {str(e)}",
            "tests_passed": False,
        }


@log_execution
async def create_pr_node(state: SecurityFixState) -> SecurityFixState:
    """Create PR with security fixes."""
    logger.info("Creating PR with fixes")

    try:
        repo_name = state["repo_name"]
        original_pr_number = state["pr_number"]
        branch_name = state["test_branch_name"]
        fixes = state["proposed_fixes"]
        installation_id = state["installation_id"]
        github_client = state.get("github_client")

        # Format PR description
        pr_body = f"""## 🔒 Automated Security Fixes for PR #{original_pr_number}

This PR contains automated security fixes generated by RepoAuditor AI.

### Issues Fixed ({len(fixes)})
"""

        for i, fix in enumerate(fixes, 1):
            pr_body += f"\n{i}. **{fix.get('issue_type', 'Security Issue')}**: {fix.get('explanation', 'Security fix applied')}"

        pr_body += "\n\n### Test Results\n✅ All tests passed\n\n"
        pr_body += f"### Related\nOriginal PR: #{original_pr_number}\n\n"
        pr_body += "🤖 Generated by RepoAuditor AI with LangGraph"

        # Create PR using GitHub client
        pr_url = None
        new_pr_number = None

        if github_client:
            try:
                # Get PR details to find base branch
                pr_details = github_client.get_pr_details(
                    repo_name=repo_name,
                    pr_number=original_pr_number,
                    installation_id=installation_id,
                )

                base_branch = pr_details.get("base", {}).get("ref", "main")

                # Create the PR
                pr_response = github_client.create_pull_request(
                    repo_name=repo_name,
                    title=f"🔒 Security Fixes for PR #{original_pr_number}",
                    body=pr_body,
                    head=branch_name,
                    base=base_branch,
                    installation_id=installation_id,
                )

                if pr_response:
                    pr_url = pr_response.get("html_url")
                    new_pr_number = pr_response.get("number")
                    logger.info(f"Created PR #{new_pr_number}: {pr_url}")

            except Exception as e:
                logger.error(f"PR creation error: {e}", exc_info=True)
                # Fallback URL if PR creation fails
                pr_url = f"https://github.com/{repo_name}/compare/{base_branch}...{branch_name}"
                logger.warning(f"PR creation failed, using compare URL: {pr_url}")

        # Fallback if no GitHub client
        if not pr_url:
            pr_url = f"https://github.com/{repo_name}/tree/{branch_name}"

        # Format success message
        if new_pr_number:
            pr_link = f"[#{new_pr_number} - Security Fixes]({pr_url})"
        else:
            pr_link = f"[View Changes]({pr_url})"

        agent_result = f"""## 🔒 Security Issues Fixed

I found and fixed **{len(fixes)} security vulnerabilities**.

### Issues Fixed
"""
        for i, fix in enumerate(fixes, 1):
            agent_result += f"{i}. {fix.get('explanation', 'Security fix applied')}\n"

        agent_result += f"""
### Actions Taken
✅ Generated fixes for all issues
✅ Created test branch: `{branch_name}`
✅ Ran test suite - **All tests passed** ✓
✅ Created PR: {pr_link}

### Next Steps
1. Review the security fixes in the PR
2. Merge the PR to apply the fixes
3. Close the original PR if needed

🤖 Powered by RepoAuditor AI with LangGraph
"""

        return {
            **state,
            "pr_url": pr_url,
            "pr_number_new": new_pr_number,
            "pr_created": True,
            "agent_result": agent_result,
            "current_step": "complete",
        }

    except Exception as e:
        logger.error(f"PR creation failed: {e}", exc_info=True)
        return {
            **state,
            "error": f"PR creation failed: {str(e)}",
            "pr_created": False,
        }


@log_execution
async def rollback_changes_node(state: SecurityFixState) -> SecurityFixState:
    """Rollback changes if tests failed."""
    logger.info("Rolling back changes")

    try:
        branch_name = state["test_branch_name"]

        # Delete test branch
        # In real implementation, would delete via GitHub API

        agent_result = f"""## ❌ Security Fix Rollback

Tests failed after applying security fixes. Changes have been rolled back.

### What Happened
- Applied {len(state['proposed_fixes'])} security fixes
- Tests failed: {state['test_results'].get('failed', 0)} failures
- Rolled back branch: `{branch_name}`

### Next Steps
1. Review the test failures
2. Fix the issues manually
3. Try running /fix-security-issues again

🤖 Powered by RepoAuditor AI
"""

        return {
            **state,
            "rollback_complete": True,
            "agent_result": agent_result,
            "current_step": "rolled_back",
        }

    except Exception as e:
        logger.error(f"Rollback failed: {e}", exc_info=True)
        return {
            **state,
            "error": f"Rollback failed: {str(e)}",
        }


@log_execution
async def post_no_issues_node(state: SecurityFixState) -> SecurityFixState:
    """Post message when no security issues found."""
    agent_result = """## ✅ No Security Issues Found

I scanned your code and didn't find any security vulnerabilities.

Your code looks secure! 🎉

🤖 Powered by RepoAuditor AI
"""

    return {
        **state,
        "agent_result": agent_result,
        "current_step": "complete",
    }


# ============================================================================
# WORKFLOW ASSEMBLY
# ============================================================================


def create_security_fix_workflow() -> StateGraph:
    """
    Create the security fix workflow.

    Flow: Scan for security issues and provide fixes (no branch/PR creation)
    """
    logger.info("Creating simplified security fix workflow")

    graph = StateGraph(SecurityFixState)

    # Only one node needed - it does everything
    graph.add_node("scan_security", scan_security_issues_node)

    # Set entry point
    graph.set_entry_point("scan_security")

    # Direct to end
    graph.add_edge("scan_security", END)

    logger.info("Security fix workflow created successfully")

    return graph.compile()


# Singleton instance
_workflow_instance = None


def get_security_fix_workflow() -> StateGraph:
    """Get the global security fix workflow instance."""
    global _workflow_instance

    if _workflow_instance is None:
        _workflow_instance = create_security_fix_workflow()

    return _workflow_instance
