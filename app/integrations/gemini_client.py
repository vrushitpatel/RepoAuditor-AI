"""Google Gemini API client for AI-powered code analysis."""

import json
from typing import Dict, Optional

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI

from app.config import settings
from app.models.review_findings import (
    ExplanationResponse,
    Finding,
    ModelConfig,
    ReviewAnalysis,
)
from app.prompts.code_review_prompts import (
    SYSTEM_PROMPT,
    format_best_practices_prompt,
    format_bugs_prompt,
    format_general_prompt,
    format_minimal_prompt,
    format_performance_prompt,
    format_security_prompt,
)
from app.utils.logger import setup_logger
from app.utils.retry import retry

logger = setup_logger(__name__)


class GeminiClient:
    """
    Google Gemini API client for AI-powered code analysis.

    Features:
    - Multiple analysis types (security, performance, bugs, best practices)
    - Structured response parsing
    - Token counting and cost tracking
    - Easy model switching (Flash vs Pro)
    - Retry logic for API failures

    Example:
        ```python
        client = GeminiClient()

        # Analyze for security issues
        findings = await client.analyze_code(pr_diff, "security")

        # Generate text
        response = await client.generate_text("Explain this code")
        ```
    """

    def __init__(
        self,
        model_config: Optional[ModelConfig] = None,
        use_flash: bool = True,
    ) -> None:
        """
        Initialize Gemini client.

        Args:
            model_config: Optional model configuration (uses default if not provided)
            use_flash: If True, uses Flash model (faster, cheaper), else uses Pro
        """
        # Use provided config or create default based on use_flash
        if model_config is None:
            model_config = ModelConfig.flash() if use_flash else ModelConfig.pro()

        self.model_config = model_config

        # Initialize the model
        self.model = ChatGoogleGenerativeAI(
            model=model_config.model_name,
            google_api_key=settings.gemini.api_key,
            temperature=model_config.temperature,
            max_output_tokens=model_config.max_output_tokens,
            top_p=model_config.top_p,
            top_k=model_config.top_k,
        )

        # Token usage tracking
        self.total_input_tokens = 0
        self.total_output_tokens = 0
        self.total_cost_usd = 0.0

        logger.info(
            f"Initialized Gemini client with model: {model_config.model_name}",
            extra={
                "extra_fields": {
                    "model": model_config.model_name,
                    "temperature": model_config.temperature,
                }
            },
        )

    @retry(max_attempts=3, delay=2.0, backoff=2.0)
    async def analyze_code(
        self,
        code_diff: str,
        analysis_type: str = "general",
    ) -> ReviewAnalysis:
        """
        Analyze code diff for specific issues.

        Args:
            code_diff: Unified diff or code changes
            analysis_type: Type of analysis - "security", "performance",
                          "best_practices", "bugs", "general", or "minimal"

        Returns:
            ReviewAnalysis object with structured findings

        Example:
            ```python
            client = GeminiClient()
            analysis = await client.analyze_code(diff, "security")

            for finding in analysis.findings:
                if finding.severity in ["CRITICAL", "HIGH"]:
                    print(f"{finding.title}: {finding.description}")
            ```

        Raises:
            ValueError: If analysis_type is not supported
        """
        # Get appropriate prompt
        if analysis_type == "security":
            prompt = format_security_prompt(code_diff)
        elif analysis_type == "performance":
            prompt = format_performance_prompt(code_diff)
        elif analysis_type == "best_practices":
            prompt = format_best_practices_prompt(code_diff)
        elif analysis_type == "bugs":
            prompt = format_bugs_prompt(code_diff)
        elif analysis_type == "general":
            prompt = format_general_prompt(code_diff)
        elif analysis_type == "minimal":
            prompt = format_minimal_prompt(code_diff)
        else:
            raise ValueError(f"Invalid analysis type: {analysis_type}")

        # Create messages
        messages = [
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=prompt),
        ]

        # Get AI response
        logger.info(f"Starting {analysis_type} analysis")
        response = await self.model.ainvoke(messages)
        content = str(response.content)

        # Estimate tokens (rough approximation: 1 token ≈ 4 characters)
        input_tokens = len(prompt) // 4
        output_tokens = len(content) // 4

        # Update tracking
        self.total_input_tokens += input_tokens
        self.total_output_tokens += output_tokens
        cost = self.model_config.calculate_cost(input_tokens, output_tokens)
        self.total_cost_usd += cost

        # Parse JSON response
        try:
            findings_data = self._extract_json(content)

            findings = [Finding(**f) for f in findings_data.get("findings", [])]

            analysis = ReviewAnalysis(
                findings=findings,
                summary=findings_data.get("summary", "Analysis complete"),
                tokens_used=input_tokens + output_tokens,
                cost_usd=cost,
            )
            analysis.count_by_severity()

            logger.info(
                f"Analysis complete: {len(findings)} findings ({analysis.critical_count} critical, {analysis.high_count} high)",
                extra={
                    "extra_fields": {
                        "analysis_type": analysis_type,
                        "total_issues": analysis.total_issues,
                        "critical": analysis.critical_count,
                        "high": analysis.high_count,
                        "tokens": input_tokens + output_tokens,
                        "cost_usd": cost,
                    }
                },
            )

            return analysis

        except (json.JSONDecodeError, KeyError, ValueError) as e:
            logger.error(
                f"Failed to parse structured response: {e}",
                extra={
                    "extra_fields": {
                        "error_type": type(e).__name__,
                        "error_msg": str(e),
                        "response_preview": content[:1000] if content else "empty",
                        "analysis_type": analysis_type,
                    }
                }
            )

            # Log full response to file for debugging
            logger.debug(f"Full AI response that failed to parse:\n{content}")

            # Fallback: Return unstructured analysis with the raw content
            return ReviewAnalysis(
                findings=[],
                summary=f"⚠️ Failed to parse AI response. Raw output:\n\n{content[:2000]}",
                tokens_used=input_tokens + output_tokens,
                cost_usd=cost,
            )

    async def generate_text(
        self,
        prompt: str,
        system_message: Optional[str] = None,
    ) -> ExplanationResponse:
        """
        Generate text response from a prompt.

        Simple general-purpose text generation method. Returns structured response
        with text, token usage, and cost tracking.

        Args:
            prompt: The prompt to send to the model
            system_message: Optional system message to set context

        Returns:
            ExplanationResponse with text, tokens, and cost

        Example:
            ```python
            client = GeminiClient(use_flash=True)

            response = await client.generate_text(
                "Explain what this PR does",
                system_message="You are a helpful code review assistant"
            )

            print(response.explanation)
            print(f"Cost: ${response.cost_usd:.4f}")
            print(f"Tokens: {response.tokens_used}")
            ```
        """
        try:
            # Build messages
            messages = []

            if system_message:
                messages.append(SystemMessage(content=system_message))

            messages.append(HumanMessage(content=prompt))

            # Invoke model
            logger.debug(f"Generating text with {len(prompt)} char prompt")

            response = await self.model.ainvoke(messages)

            # Extract text content
            text = str(response.content)

            # Track token usage
            input_tokens = response.usage_metadata.get("input_tokens", 0)
            output_tokens = response.usage_metadata.get("output_tokens", 0)
            total_tokens = input_tokens + output_tokens

            # Update tracking
            self.total_input_tokens += input_tokens
            self.total_output_tokens += output_tokens

            # Calculate cost
            cost_usd = self.model_config.calculate_cost(input_tokens, output_tokens)
            self.total_cost_usd += cost_usd

            logger.info(
                f"Text generation complete: {output_tokens} tokens, ${cost_usd:.4f}",
                extra={
                    "extra_fields": {
                        "input_tokens": input_tokens,
                        "output_tokens": output_tokens,
                        "total_tokens": total_tokens,
                        "cost_usd": cost_usd,
                        "text_length": len(text),
                    }
                },
            )

            return ExplanationResponse(
                explanation=text,
                tokens_used=total_tokens,
                cost_usd=cost_usd,
            )

        except ValueError as e:
            logger.error(f"Invalid input for text generation: {e}", exc_info=True)
            raise
        except RuntimeError as e:
            logger.error(f"Runtime error during text generation: {e}", exc_info=True)
            raise
        except Exception as e:
            logger.error(
                f"Unexpected error during text generation: {e}",
                exc_info=True,
                extra={"extra_fields": {"error_type": type(e).__name__}},
            )
            raise

    def _fix_json_string(self, json_str: str) -> str:
        """
        Attempt to fix common JSON formatting issues.

        Args:
            json_str: Potentially malformed JSON string

        Returns:
            Fixed JSON string
        """
        import re

        # Remove any trailing commas before } or ]
        json_str = re.sub(r',(\s*[}\]])', r'\1', json_str)

        # Try to fix unescaped newlines within string values
        lines = json_str.split('\n')
        fixed_lines = []
        inside_string = False
        current_line = ""

        for line in lines:
            # Count unescaped quotes to determine if we're inside a string
            quote_count = 0
            i = 0
            while i < len(line):
                if line[i] == '"' and (i == 0 or line[i-1] != '\\'):
                    quote_count += 1
                i += 1

            # If we're inside a string from previous line, append without newline
            if inside_string:
                current_line += " " + line.strip()
            else:
                if current_line:
                    fixed_lines.append(current_line)
                current_line = line

            # Update inside_string state
            if quote_count % 2 == 1:
                inside_string = not inside_string

        # Don't forget last line
        if current_line:
            fixed_lines.append(current_line)

        json_str = '\n'.join(fixed_lines)

        return json_str

    def _extract_json(self, content: str) -> Dict:
        """
        Extract JSON from response content.

        Attempts parsing in order:
          1. Direct json.loads on the raw/unwrapped string (no mutation).
          2. json.loads after running _fix_json_string (handles minor formatting issues).
          3. Partial-findings salvage — recovers complete objects from a truncated response.

        Args:
            content: Response content that may contain JSON

        Returns:
            Parsed JSON dict

        Raises:
            json.JSONDecodeError: If all three attempts fail
        """
        # --- Step 1: unwrap markdown code fences if present ---
        json_str = content.strip()

        if "```json" in content:
            start = content.find("```json") + 7
            end = content.find("```", start)
            if end > start:
                json_str = content[start:end].strip()
        elif "```" in content:
            start = content.find("```") + 3
            end = content.find("```", start)
            if end > start:
                json_str = content[start:end].strip()

        # Locate the outermost JSON object boundaries if not yet isolated
        if not json_str.startswith("{"):
            start_idx = content.find("{")
            end_idx = content.rfind("}")
            if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
                json_str = content[start_idx:end_idx + 1]

        # --- Attempt 1: plain parse (no mutation) ---
        try:
            return json.loads(json_str)
        except json.JSONDecodeError:
            pass

        # --- Attempt 2: parse after applying the string fixer ---
        try:
            return json.loads(self._fix_json_string(json_str))
        except json.JSONDecodeError:
            pass

        # --- Attempt 3: salvage complete finding objects from a truncated response ---
        try:
            salvaged = self._salvage_partial_findings(content)
            logger.warning(
                f"JSON was truncated — salvaged {len(salvaged.get('findings', []))} "
                "complete findings from partial response",
                extra={"extra_fields": {"content_length": len(content)}},
            )
            return salvaged
        except Exception:
            pass

        # All attempts failed — log and raise so the caller can fall back gracefully
        logger.error(
            "Failed to parse AI response as JSON after all attempts",
            extra={
                "extra_fields": {
                    "content_preview": content[:500],
                    "json_str_preview": json_str[:500],
                }
            },
        )
        raise json.JSONDecodeError("Unable to parse response", json_str, 0)

    def _salvage_partial_findings(self, content: str) -> Dict:
        """
        Recover complete finding objects from a JSON response that was cut off mid-way.

        Walks the raw content character-by-character tracking brace depth.
        Every fully closed ``{...}`` object inside the ``findings`` array is
        individually parsed and kept; incomplete trailing objects are dropped.

        Args:
            content: Raw (potentially truncated) response string

        Returns:
            Dict with ``findings`` list containing only complete objects

        Raises:
            ValueError: If the ``findings`` array cannot be located at all
        """
        findings_key = content.find('"findings"')
        if findings_key == -1:
            raise ValueError("No 'findings' key in content")

        bracket_start = content.find("[", findings_key)
        if bracket_start == -1:
            raise ValueError("No findings array in content")

        findings = []
        depth = 0
        obj_start = -1

        for i, ch in enumerate(content[bracket_start + 1:], start=bracket_start + 1):
            if ch == "{":
                if depth == 0:
                    obj_start = i
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0 and obj_start != -1:
                    obj_text = content[obj_start: i + 1]
                    try:
                        findings.append(json.loads(obj_text))
                    except json.JSONDecodeError:
                        pass  # skip any individually malformed objects
                    obj_start = -1
            elif ch == "]" and depth == 0:
                break  # clean end of array

        return {
            "findings": findings,
            "summary": (
                f"Partial analysis: {len(findings)} findings recovered "
                "(response was truncated before completion)"
            ),
        }
