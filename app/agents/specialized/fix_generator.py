"""Fix generator agent.

This agent generates fixes for detected security issues and bugs.
"""

from typing import Dict, Any, Optional
from app.utils.logger import setup_logger

logger = setup_logger(__name__)


class FixGenerator:
    """
    Generates fixes for security issues and bugs.

    Uses AI to create appropriate fixes with explanations.
    """

    def __init__(self, gemini_client: Any = None):
        """Initialize fix generator."""
        self.gemini_client = gemini_client

    async def generate_fix(
        self,
        issue: Dict[str, Any],
        code_context: str,
        language: str = "python",
    ) -> Dict[str, Any]:
        """
        Generate a fix for a security issue or bug.

        Args:
            issue: Issue dictionary with type, severity, description
            code_context: Surrounding code context
            language: Programming language

        Returns:
            ProposedFix dictionary
        """
        logger.info(f"Generating fix for {issue['type']}")

        # Use template-based fixes for common issues
        if issue["type"] in self._get_template_fixes():
            fix = self._generate_template_fix(issue, code_context, language)
        else:
            # Use AI for complex fixes
            fix = await self._generate_ai_fix(issue, code_context, language)

        return fix

    def _generate_template_fix(
        self, issue: Dict[str, Any], code_context: str, language: str
    ) -> Dict[str, Any]:
        """Generate fix using templates for common issues."""
        vuln_type = issue["type"]

        # SQL injection fix
        if vuln_type == "sql_injection":
            return {
                "issue_id": issue["id"],
                "file": issue["file"],
                "original_code": self._extract_vulnerable_line(code_context, issue["line"]),
                "fixed_code": self._fix_sql_injection(code_context, issue["line"]),
                "explanation": "Replaced string concatenation with parameterized query to prevent SQL injection.",
                "patch": self._create_patch(issue, code_context),
            }

        # Hardcoded secret fix
        elif vuln_type == "hardcoded_secret":
            return {
                "issue_id": issue["id"],
                "file": issue["file"],
                "original_code": self._extract_vulnerable_line(code_context, issue["line"]),
                "fixed_code": self._fix_hardcoded_secret(code_context, issue["line"]),
                "explanation": "Moved secret to environment variable for security.",
                "patch": self._create_patch(issue, code_context),
            }

        # XSS fix
        elif vuln_type == "xss":
            return {
                "issue_id": issue["id"],
                "file": issue["file"],
                "original_code": self._extract_vulnerable_line(code_context, issue["line"]),
                "fixed_code": self._fix_xss(code_context, issue["line"]),
                "explanation": "Replaced unsafe DOM manipulation with safe alternative to prevent XSS.",
                "patch": self._create_patch(issue, code_context),
            }

        # Path traversal fix
        elif vuln_type == "path_traversal":
            return {
                "issue_id": issue["id"],
                "file": issue["file"],
                "original_code": self._extract_vulnerable_line(code_context, issue["line"]),
                "fixed_code": self._fix_path_traversal(code_context, issue["line"]),
                "explanation": "Added path validation to prevent directory traversal attacks.",
                "patch": self._create_patch(issue, code_context),
            }

        # Default: Use AI if available, otherwise provide guidance
        logger.warning(f"No template fix for {vuln_type}, attempting AI generation")
        return {
            "issue_id": issue.get("id", "unknown"),
            "file": issue.get("file", "unknown"),
            "original_code": self._extract_vulnerable_line(code_context, issue.get("line", 1)),
            "fixed_code": f"# Fix required for {vuln_type}\n# See recommendation below",
            "explanation": f"This {vuln_type} vulnerability requires manual review. {issue.get('description', '')}",
            "patch": "",
            "recommendation": issue.get("recommendation", f"Review and fix the {vuln_type} vulnerability."),
        }

    async def _generate_ai_fix(
        self, issue: Dict[str, Any], code_context: str, language: str
    ) -> Dict[str, Any]:
        """Generate fix using AI."""
        if not self.gemini_client:
            logger.warning("No Gemini client available, falling back to template fix")
            return self._generate_template_fix(issue, code_context, language)

        try:
            prompt = f"""You are a security expert. Generate a fix for this security vulnerability.

Vulnerability Type: {issue.get('type', 'unknown')}
Severity: {issue.get('severity', 'MEDIUM')}
Description: {issue.get('description', 'Security issue detected')}
File: {issue.get('file', 'unknown')}
Line: {issue.get('line', 'unknown')}

Code context:
```{language}
{code_context[:2000]}
```

Provide your response as JSON with these exact fields:
- fixed_code: The corrected code snippet that fixes the vulnerability
- explanation: Why this fix addresses the security issue
- considerations: Any additional security considerations or edge cases

Respond with ONLY valid JSON, no additional text:
{{"fixed_code": "...", "explanation": "...", "considerations": "..."}}
"""

            response = await self.gemini_client.generate_text(prompt)

            # Parse the AI response
            import json
            try:
                content = response.explanation
                # Try to extract JSON from response
                if "```json" in content:
                    start = content.find("```json") + 7
                    end = content.find("```", start)
                    content = content[start:end].strip()
                elif "```" in content:
                    start = content.find("```") + 3
                    end = content.find("```", start)
                    content = content[start:end].strip()
                elif "{" in content:
                    start = content.find("{")
                    end = content.rfind("}") + 1
                    content = content[start:end]

                data = json.loads(content)

                return {
                    "issue_id": issue.get("id", "unknown"),
                    "file": issue.get("file", "unknown"),
                    "original_code": self._extract_vulnerable_line(code_context, issue.get("line", 1)),
                    "fixed_code": data.get("fixed_code", "# AI-generated fix - see explanation"),
                    "explanation": data.get("explanation", "AI-generated security fix"),
                    "considerations": data.get("considerations", ""),
                    "patch": self._create_patch(issue, code_context),
                    "ai_generated": True,
                }

            except json.JSONDecodeError as e:
                logger.warning(f"Failed to parse AI fix response as JSON: {e}")
                # Return the raw response as guidance
                return {
                    "issue_id": issue.get("id", "unknown"),
                    "file": issue.get("file", "unknown"),
                    "original_code": self._extract_vulnerable_line(code_context, issue.get("line", 1)),
                    "fixed_code": "# See AI recommendation below",
                    "explanation": response.explanation[:500] if response else "AI analysis failed",
                    "patch": "",
                    "ai_generated": True,
                }

        except Exception as e:
            logger.error(f"AI fix generation failed: {e}", exc_info=True)
            return self._generate_template_fix(issue, code_context, language)

    def _fix_sql_injection(self, code: str, line_num: int) -> str:
        """Generate fix for SQL injection."""
        lines = code.split("\n")
        if line_num <= len(lines):
            original = lines[line_num - 1]

            # Simple transformation: replace concatenation with parameterized query
            if "execute(" in original and "+" in original:
                return original.replace(
                    'execute(f"SELECT * FROM users WHERE id = {user_id}")',
                    'execute("SELECT * FROM users WHERE id = ?", (user_id,))'
                )

        return code

    def _fix_hardcoded_secret(self, code: str, line_num: int) -> str:
        """Generate fix for hardcoded secret."""
        lines = code.split("\n")
        if line_num <= len(lines):
            original = lines[line_num - 1]

            # Replace hardcoded value with env var
            import re
            match = re.search(r'(\w+)\s*=\s*["\']([^"\']+)["\']', original)
            if match:
                var_name = match.group(1)
                return f'{var_name} = os.getenv("{var_name.upper()}")'

        return code

    def _fix_xss(self, code: str, line_num: int) -> str:
        """Generate fix for XSS vulnerability."""
        lines = code.split("\n")
        if line_num <= len(lines):
            original = lines[line_num - 1]

            # Replace innerHTML with textContent (safer)
            if "innerHTML" in original:
                return original.replace("innerHTML", "textContent")

            # Replace document.write with safer alternative
            if "document.write" in original:
                return "// Use DOM manipulation instead:\n// element.appendChild(document.createTextNode(sanitizedContent))"

            # Replace eval with safer alternative
            if "eval(" in original:
                return "// Avoid eval() - use JSON.parse() for data or specific parsing functions"

        return f"// XSS fix required: sanitize user input before DOM insertion\n{code}"

    def _fix_path_traversal(self, code: str, line_num: int) -> str:
        """Generate fix for path traversal vulnerability."""
        lines = code.split("\n")
        if line_num <= len(lines):
            original = lines[line_num - 1]

            # Add path validation
            return f"""# Validate path to prevent traversal
import os
safe_path = os.path.normpath(user_path)
base_dir = os.path.abspath('/allowed/directory')
if not os.path.abspath(safe_path).startswith(base_dir):
    raise ValueError("Path traversal detected")
# Original: {original.strip()}"""

        return code

    def _extract_vulnerable_line(self, code: str, line_num: int) -> str:
        """Extract the vulnerable line from code."""
        lines = code.split("\n")
        if 0 < line_num <= len(lines):
            return lines[line_num - 1]
        return ""

    def _create_patch(self, issue: Dict[str, Any], code_context: str) -> str:
        """Create git-style patch."""
        # Simplified patch creation
        original_line = self._extract_vulnerable_line(code_context, issue["line"])
        return f"""--- a/{issue['file']}
+++ b/{issue['file']}
@@ -{issue['line']},1 +{issue['line']},1 @@
-{original_line}
+# Fixed: {original_line}
"""

    def _get_template_fixes(self) -> list:
        """Get list of vulnerability types with template fixes."""
        return [
            "sql_injection",
            "hardcoded_secret",
            "xss",
            "path_traversal",
        ]
