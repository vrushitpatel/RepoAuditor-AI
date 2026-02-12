"""Bug detector agent.

Detects common bugs and code issues.
"""

import re
import json
from typing import List, Dict, Any
from app.utils.logger import setup_logger
from app.prompts.code_review_prompts import format_auto_fix_prompt

logger = setup_logger(__name__)


class BugDetector:
    """Detects bugs and code issues."""

    def __init__(self, gemini_client: Any = None):
        """Initialize bug detector."""
        self.gemini_client = gemini_client

        # Common bug patterns
        self.patterns = {
            "null_pointer": [
                r"\.(\w+)\s*\(",  # Method call without null check
                r"\[\w+\]",  # Array access without bounds check
            ],
            "logic_error": [
                r"if.*==.*True",  # Comparing to True/False
                r"while\s+True:",  # Infinite loop
            ],
            "type_error": [
                r"\+\s*['\"]",  # String concatenation with non-string
            ],
        }

    async def detect(
        self, code: str, language: str = "python"
    ) -> List[Dict[str, Any]]:
        """
        Detect bugs in code using AI-powered analysis.

        Args:
            code: Code to analyze
            language: Programming language

        Returns:
            List of Bug dictionaries with fixes
        """
        logger.info(f"Detecting bugs in {language} code")

        # Use AI-powered detection if Gemini client available
        if self.gemini_client:
            try:
                prompt = format_auto_fix_prompt(code)
                response = await self.gemini_client.generate_async(prompt)

                # Parse JSON response
                result = json.loads(response)
                findings = result.get("findings", [])

                # Convert findings to bug format with fixes
                bugs = []
                for finding in findings:
                    bug = {
                        "id": f"bug_{finding['type']}_{finding['location']['line_start']}",
                        "type": finding["type"],
                        "severity": finding["severity"],
                        "file": finding["location"]["file_path"],
                        "line": finding["location"]["line_start"],
                        "description": finding["description"],
                        "recommendation": finding["recommendation"],
                        "original_code": finding.get("original_code", ""),
                        "fixed_code": finding.get("fixed_code", ""),
                        "fix_explanation": finding.get("fix_explanation", ""),
                        "confidence": 0.9,
                    }
                    bugs.append(bug)

                logger.info(f"AI detected {len(bugs)} bugs with fixes")
                return bugs

            except Exception as e:
                logger.error(f"AI bug detection failed: {e}, falling back to pattern matching")

        # Fallback to pattern matching
        bugs = []
        lines = code.split("\n")

        for line_num, line in enumerate(lines, start=1):
            # Check patterns
            for bug_type, patterns in self.patterns.items():
                for pattern in patterns:
                    if re.search(pattern, line):
                        bug = {
                            "id": f"bug_{bug_type}_{line_num}",
                            "type": bug_type,
                            "severity": "MEDIUM",
                            "file": "unknown",
                            "line": line_num,
                            "description": f"Potential {bug_type} detected",
                            "confidence": 0.6,
                        }
                        bugs.append(bug)
                        break

        logger.info(f"Pattern matching detected {len(bugs)} potential bugs")

        return bugs
