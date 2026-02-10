"""Unit tests for security scanner."""

import pytest
from unittest.mock import Mock, AsyncMock
from typing import List, Dict, Any

from app.agents.specialized.security_scanner import SecurityScanner


class TestSecurityScannerInitialization:
    """Tests for SecurityScanner initialization."""

    def test_initialization_without_client(self) -> None:
        """Test scanner initialization without Gemini client."""
        scanner = SecurityScanner()

        assert scanner.gemini_client is None
        assert "sql_injection" in scanner.patterns
        assert "hardcoded_secret" in scanner.patterns
        assert "xss" in scanner.patterns
        assert "path_traversal" in scanner.patterns

    def test_initialization_with_client(self, mock_gemini_client: Mock) -> None:
        """Test scanner initialization with Gemini client."""
        scanner = SecurityScanner(gemini_client=mock_gemini_client)

        assert scanner.gemini_client == mock_gemini_client


class TestSQLInjectionDetection:
    """Tests for SQL injection detection."""

    @pytest.fixture
    def scanner(self) -> SecurityScanner:
        return SecurityScanner()

    @pytest.mark.asyncio
    async def test_detect_sql_injection_fstring(self, scanner: SecurityScanner) -> None:
        """Test detection of SQL injection via f-string."""
        code = '''
def get_user(user_id):
    query = f"SELECT * FROM users WHERE id = {user_id}"
    cursor.execute(query)
'''
        issues = await scanner.scan(code)

        sql_issues = [i for i in issues if i["type"] == "sql_injection"]
        assert len(sql_issues) >= 1
        assert sql_issues[0]["severity"] == "CRITICAL"
        assert sql_issues[0]["cwe_id"] == "CWE-89"

    @pytest.mark.asyncio
    async def test_detect_sql_injection_concatenation(self, scanner: SecurityScanner) -> None:
        """Test detection of SQL injection via string concatenation."""
        code = '''
query = "SELECT * FROM users WHERE id = " + user_id
cursor.execute(query)
'''
        issues = await scanner.scan(code)

        sql_issues = [i for i in issues if i["type"] == "sql_injection"]
        assert len(sql_issues) >= 1

    @pytest.mark.asyncio
    async def test_safe_parameterized_query_not_detected(
        self, scanner: SecurityScanner
    ) -> None:
        """Test that parameterized queries are not flagged."""
        code = '''
def get_user(user_id):
    cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
    return cursor.fetchone()
'''
        issues = await scanner.scan(code)

        sql_issues = [i for i in issues if i["type"] == "sql_injection"]
        assert len(sql_issues) == 0


class TestHardcodedSecretDetection:
    """Tests for hardcoded secret detection."""

    @pytest.fixture
    def scanner(self) -> SecurityScanner:
        return SecurityScanner()

    @pytest.mark.asyncio
    async def test_detect_api_key(self, scanner: SecurityScanner) -> None:
        """Test detection of hardcoded API keys."""
        code = '''
API_KEY = "sk-1234567890abcdefghijklmnopqrstuvwxyz"
'''
        issues = await scanner.scan(code)

        secret_issues = [i for i in issues if i["type"] == "hardcoded_secret"]
        assert len(secret_issues) >= 1
        assert secret_issues[0]["severity"] == "HIGH"
        assert secret_issues[0]["cwe_id"] == "CWE-798"

    @pytest.mark.asyncio
    async def test_detect_password(self, scanner: SecurityScanner) -> None:
        """Test detection of hardcoded passwords."""
        code = '''
password = "supersecretpassword123456"
'''
        issues = await scanner.scan(code)

        secret_issues = [i for i in issues if i["type"] == "hardcoded_secret"]
        assert len(secret_issues) >= 1

    @pytest.mark.asyncio
    async def test_detect_aws_key(self, scanner: SecurityScanner) -> None:
        """Test detection of AWS credentials."""
        code = '''
AWS_SECRET_KEY = "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY"
'''
        issues = await scanner.scan(code)

        secret_issues = [i for i in issues if i["type"] == "hardcoded_secret"]
        assert len(secret_issues) >= 1

    @pytest.mark.asyncio
    async def test_environment_variable_not_detected(
        self, scanner: SecurityScanner
    ) -> None:
        """Test that environment variable usage is not flagged."""
        code = '''
import os
API_KEY = os.environ.get("API_KEY")
'''
        issues = await scanner.scan(code)

        secret_issues = [i for i in issues if i["type"] == "hardcoded_secret"]
        assert len(secret_issues) == 0


class TestXSSDetection:
    """Tests for XSS detection."""

    @pytest.fixture
    def scanner(self) -> SecurityScanner:
        return SecurityScanner()

    @pytest.mark.asyncio
    async def test_detect_innerhtml(self, scanner: SecurityScanner) -> None:
        """Test detection of innerHTML usage."""
        code = '''
element.innerHTML = userInput;
'''
        issues = await scanner.scan(code, language="javascript")

        xss_issues = [i for i in issues if i["type"] == "xss"]
        assert len(xss_issues) >= 1
        assert xss_issues[0]["severity"] == "HIGH"
        assert xss_issues[0]["cwe_id"] == "CWE-79"

    @pytest.mark.asyncio
    async def test_detect_document_write(self, scanner: SecurityScanner) -> None:
        """Test detection of document.write usage."""
        code = '''
document.write(userInput);
'''
        issues = await scanner.scan(code, language="javascript")

        xss_issues = [i for i in issues if i["type"] == "xss"]
        assert len(xss_issues) >= 1

    @pytest.mark.asyncio
    async def test_detect_eval(self, scanner: SecurityScanner) -> None:
        """Test detection of eval usage."""
        code = '''
result = eval(user_code)
'''
        issues = await scanner.scan(code)

        xss_issues = [i for i in issues if i["type"] == "xss"]
        assert len(xss_issues) >= 1


class TestPathTraversalDetection:
    """Tests for path traversal detection."""

    @pytest.fixture
    def scanner(self) -> SecurityScanner:
        return SecurityScanner()

    @pytest.mark.asyncio
    async def test_detect_directory_traversal(self, scanner: SecurityScanner) -> None:
        """Test detection of directory traversal patterns."""
        code = '''
path = "../../../etc/passwd"
with open(path) as f:
    data = f.read()
'''
        issues = await scanner.scan(code)

        path_issues = [i for i in issues if i["type"] == "path_traversal"]
        assert len(path_issues) >= 1
        assert path_issues[0]["severity"] == "HIGH"
        assert path_issues[0]["cwe_id"] == "CWE-22"

    @pytest.mark.asyncio
    async def test_detect_file_concat(self, scanner: SecurityScanner) -> None:
        """Test detection of file path concatenation."""
        code = '''
with open("data/" + user_filename) as f:
    return f.read()
'''
        issues = await scanner.scan(code)

        path_issues = [i for i in issues if i["type"] == "path_traversal"]
        assert len(path_issues) >= 1


class TestCommentSkipping:
    """Tests for comment handling."""

    @pytest.fixture
    def scanner(self) -> SecurityScanner:
        return SecurityScanner()

    @pytest.mark.asyncio
    async def test_skip_python_comments(self, scanner: SecurityScanner) -> None:
        """Test that Python comments are skipped."""
        code = '''
# API_KEY = "sk-1234567890abcdefghijklmnopqrstuvwxyz"
# password = "supersecretpassword123456"
'''
        issues = await scanner.scan(code)

        assert len(issues) == 0

    @pytest.mark.asyncio
    async def test_skip_js_comments(self, scanner: SecurityScanner) -> None:
        """Test that JavaScript comments are skipped."""
        code = '''
// API_KEY = "sk-1234567890abcdefghijklmnopqrstuvwxyz"
// password = "supersecretpassword123456"
'''
        issues = await scanner.scan(code, language="javascript")

        assert len(issues) == 0

    @pytest.mark.asyncio
    async def test_code_after_comment_char_detected(
        self, scanner: SecurityScanner
    ) -> None:
        """Test that code with comment char in middle is still detected."""
        code = '''
API_KEY = "sk-1234567890abcdefghijklmnopqrstuvwxyz"  # This is dangerous
'''
        issues = await scanner.scan(code)

        # The line doesn't START with #, so it should be scanned
        secret_issues = [i for i in issues if i["type"] == "hardcoded_secret"]
        assert len(secret_issues) >= 1


class TestDeduplication:
    """Tests for issue deduplication."""

    @pytest.fixture
    def scanner(self) -> SecurityScanner:
        return SecurityScanner()

    @pytest.mark.asyncio
    async def test_deduplicates_same_type_same_line(
        self, scanner: SecurityScanner
    ) -> None:
        """Test that duplicate issues on same line are removed."""
        # This code has multiple SQL injection patterns on same line
        code = '''
execute(f"SELECT * FROM users WHERE id = {id} AND name = " + name)
'''
        issues = await scanner.scan(code)

        # Should only have one SQL injection issue per line
        line_issues: Dict[int, List[Dict[str, Any]]] = {}
        for issue in issues:
            line = issue["line"]
            if line not in line_issues:
                line_issues[line] = []
            line_issues[line].append(issue)

        for line, line_issue_list in line_issues.items():
            sql_issues = [i for i in line_issue_list if i["type"] == "sql_injection"]
            assert len(sql_issues) <= 1, f"Line {line} has multiple SQL injection issues"


class TestSeverityMapping:
    """Tests for severity level mapping."""

    @pytest.fixture
    def scanner(self) -> SecurityScanner:
        return SecurityScanner()

    def test_sql_injection_is_critical(self, scanner: SecurityScanner) -> None:
        """Test that SQL injection is CRITICAL."""
        severity = scanner._get_severity("sql_injection")
        assert severity == "CRITICAL"

    def test_hardcoded_secret_is_high(self, scanner: SecurityScanner) -> None:
        """Test that hardcoded secret is HIGH."""
        severity = scanner._get_severity("hardcoded_secret")
        assert severity == "HIGH"

    def test_xss_is_high(self, scanner: SecurityScanner) -> None:
        """Test that XSS is HIGH."""
        severity = scanner._get_severity("xss")
        assert severity == "HIGH"

    def test_path_traversal_is_high(self, scanner: SecurityScanner) -> None:
        """Test that path traversal is HIGH."""
        severity = scanner._get_severity("path_traversal")
        assert severity == "HIGH"

    def test_command_injection_is_critical(self, scanner: SecurityScanner) -> None:
        """Test that command injection is CRITICAL."""
        severity = scanner._get_severity("command_injection")
        assert severity == "CRITICAL"

    def test_unknown_type_is_medium(self, scanner: SecurityScanner) -> None:
        """Test that unknown type defaults to MEDIUM."""
        severity = scanner._get_severity("unknown_type")
        assert severity == "MEDIUM"


class TestCWEMapping:
    """Tests for CWE ID mapping."""

    @pytest.fixture
    def scanner(self) -> SecurityScanner:
        return SecurityScanner()

    def test_sql_injection_cwe(self, scanner: SecurityScanner) -> None:
        """Test SQL injection CWE ID."""
        cwe = scanner._get_cwe_id("sql_injection")
        assert cwe == "CWE-89"

    def test_hardcoded_secret_cwe(self, scanner: SecurityScanner) -> None:
        """Test hardcoded secret CWE ID."""
        cwe = scanner._get_cwe_id("hardcoded_secret")
        assert cwe == "CWE-798"

    def test_xss_cwe(self, scanner: SecurityScanner) -> None:
        """Test XSS CWE ID."""
        cwe = scanner._get_cwe_id("xss")
        assert cwe == "CWE-79"

    def test_path_traversal_cwe(self, scanner: SecurityScanner) -> None:
        """Test path traversal CWE ID."""
        cwe = scanner._get_cwe_id("path_traversal")
        assert cwe == "CWE-22"

    def test_command_injection_cwe(self, scanner: SecurityScanner) -> None:
        """Test command injection CWE ID."""
        cwe = scanner._get_cwe_id("command_injection")
        assert cwe == "CWE-78"

    def test_unknown_type_returns_none(self, scanner: SecurityScanner) -> None:
        """Test that unknown type returns None."""
        cwe = scanner._get_cwe_id("unknown_type")
        assert cwe is None


class TestDescriptions:
    """Tests for vulnerability descriptions."""

    @pytest.fixture
    def scanner(self) -> SecurityScanner:
        return SecurityScanner()

    def test_sql_injection_description(self, scanner: SecurityScanner) -> None:
        """Test SQL injection description."""
        desc = scanner._get_description("sql_injection")
        assert "SQL injection" in desc
        assert len(desc) > 20

    def test_hardcoded_secret_description(self, scanner: SecurityScanner) -> None:
        """Test hardcoded secret description."""
        desc = scanner._get_description("hardcoded_secret")
        assert "secret" in desc.lower() or "hardcoded" in desc.lower()

    def test_unknown_type_description(self, scanner: SecurityScanner) -> None:
        """Test unknown type description."""
        desc = scanner._get_description("unknown_type")
        assert "vulnerability" in desc.lower()


class TestCleanCode:
    """Tests with clean code that should have no issues."""

    @pytest.fixture
    def scanner(self) -> SecurityScanner:
        return SecurityScanner()

    @pytest.mark.asyncio
    async def test_clean_python_code(self, scanner: SecurityScanner) -> None:
        """Test that clean Python code has no issues."""
        code = '''
"""Clean module with no vulnerabilities."""

import os
from typing import Optional

def get_user(user_id: int) -> Optional[dict]:
    """Get user by ID safely."""
    # Use parameterized query
    cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
    return cursor.fetchone()

def load_config():
    """Load configuration from environment."""
    api_key = os.environ.get("API_KEY")
    return {"api_key": api_key}
'''
        issues = await scanner.scan(code)

        # Should have no SQL injection or hardcoded secrets
        sql_issues = [i for i in issues if i["type"] == "sql_injection"]
        secret_issues = [i for i in issues if i["type"] == "hardcoded_secret"]

        assert len(sql_issues) == 0
        assert len(secret_issues) == 0


class TestAIPoweredScanning:
    """Tests for AI-powered scanning."""

    @pytest.mark.asyncio
    async def test_scan_without_ai_client(self) -> None:
        """Test scanning works without AI client."""
        scanner = SecurityScanner()

        code = '''
API_KEY = "sk-1234567890abcdefghijklmnop"
'''
        issues = await scanner.scan(code)

        # Should still find pattern-based issues
        assert len(issues) >= 1

    @pytest.mark.asyncio
    async def test_scan_with_ai_client(self, mock_gemini_client: AsyncMock) -> None:
        """Test scanning with AI client enabled."""
        # Create mock analysis response
        mock_finding = Mock()
        mock_finding.type = "security"
        mock_finding.severity = "HIGH"
        mock_finding.description = "AI detected security issue"
        mock_finding.recommendation = "Fix this"
        mock_finding.location = Mock()
        mock_finding.location.file_path = "test.py"
        mock_finding.location.line_start = 5

        mock_analysis = Mock()
        mock_analysis.findings = [mock_finding]

        mock_gemini_client.analyze_code = AsyncMock(return_value=mock_analysis)

        scanner = SecurityScanner(gemini_client=mock_gemini_client)

        code = '''
def vulnerable():
    pass
'''
        issues = await scanner.scan(code)

        # Should have called analyze_code
        mock_gemini_client.analyze_code.assert_called_once()

        # Should include AI findings
        ai_issues = [i for i in issues if i["id"].startswith("ai_")]
        assert len(ai_issues) >= 1

    @pytest.mark.asyncio
    async def test_scan_handles_ai_failure(self, mock_gemini_client: AsyncMock) -> None:
        """Test that AI failures are handled gracefully."""
        mock_gemini_client.analyze_code = AsyncMock(
            side_effect=Exception("AI service unavailable")
        )

        scanner = SecurityScanner(gemini_client=mock_gemini_client)

        code = '''
API_KEY = "sk-1234567890abcdefghijklmnop"
'''
        # Should not raise, should still return pattern-based results
        issues = await scanner.scan(code)

        # Should still find pattern-based issues
        assert len(issues) >= 1


class TestEdgeCases:
    """Tests for edge cases."""

    @pytest.fixture
    def scanner(self) -> SecurityScanner:
        return SecurityScanner()

    @pytest.mark.asyncio
    async def test_empty_code(self, scanner: SecurityScanner) -> None:
        """Test scanning empty code."""
        issues = await scanner.scan("")

        assert issues == []

    @pytest.mark.asyncio
    async def test_whitespace_only(self, scanner: SecurityScanner) -> None:
        """Test scanning whitespace-only code."""
        issues = await scanner.scan("   \n\n   \t\t\n   ")

        assert issues == []

    @pytest.mark.asyncio
    async def test_very_long_line(self, scanner: SecurityScanner) -> None:
        """Test scanning very long lines."""
        # Create a long line with a vulnerability
        long_string = "a" * 1000
        code = f'api_key = "{long_string}"'

        issues = await scanner.scan(code)

        # Should still detect the pattern
        secret_issues = [i for i in issues if i["type"] == "hardcoded_secret"]
        assert len(secret_issues) >= 1

    @pytest.mark.asyncio
    async def test_unicode_content(self, scanner: SecurityScanner) -> None:
        """Test scanning code with unicode characters."""
        code = '''
# 这是一个注释
API_KEY = "sk-1234567890abcdefghijklmnop"
# Ключ API
'''
        issues = await scanner.scan(code)

        # Should still find the secret
        secret_issues = [i for i in issues if i["type"] == "hardcoded_secret"]
        assert len(secret_issues) >= 1


class TestIssueStructure:
    """Tests for issue structure validity."""

    @pytest.fixture
    def scanner(self) -> SecurityScanner:
        return SecurityScanner()

    @pytest.mark.asyncio
    async def test_issue_has_required_fields(self, scanner: SecurityScanner) -> None:
        """Test that issues have all required fields."""
        code = '''
API_KEY = "sk-1234567890abcdefghijklmnop"
'''
        issues = await scanner.scan(code)

        assert len(issues) >= 1
        issue = issues[0]

        # Check required fields
        assert "id" in issue
        assert "severity" in issue
        assert "type" in issue
        assert "file" in issue
        assert "line" in issue
        assert "description" in issue
        assert "confidence" in issue

    @pytest.mark.asyncio
    async def test_line_numbers_are_correct(self, scanner: SecurityScanner) -> None:
        """Test that line numbers are accurate."""
        code = '''line 1
line 2
API_KEY = "sk-1234567890abcdefghijklmnop"
line 4
'''
        issues = await scanner.scan(code)

        secret_issues = [i for i in issues if i["type"] == "hardcoded_secret"]
        assert len(secret_issues) >= 1
        assert secret_issues[0]["line"] == 3  # Line 3 (1-indexed)
