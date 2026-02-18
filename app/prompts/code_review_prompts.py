"""Prompt templates for code review and analysis."""

from typing import Dict

# Base system prompt for code review
SYSTEM_PROMPT = """You are an expert code reviewer with deep knowledge of software engineering best practices, security vulnerabilities, and performance optimization. You identify potential errors and issues in code WITHOUT providing fixes or code solutions. Your role is to point out problems, not solve them."""

# Analysis type prompts
SECURITY_ANALYSIS_PROMPT = """Analyze the following code diff for security vulnerabilities:

Focus on:
1. **SQL Injection**: Check for unsanitized user input in database queries
2. **XSS (Cross-Site Scripting)**: Look for unescaped user input in HTML/JavaScript
3. **Authentication/Authorization**: Verify proper access controls
4. **Secrets in Code**: Check for hardcoded passwords, API keys, tokens
5. **Path Traversal**: Look for file system access without validation
6. **Command Injection**: Check for user input in system commands
7. **Insecure Deserialization**: Look for unsafe object deserialization
8. **CSRF**: Check for missing CSRF tokens in forms
9. **Sensitive Data Exposure**: Look for logging/storing sensitive data
10. **Cryptography Issues**: Check for weak encryption or hashing

For each issue found, provide:
- Severity (CRITICAL/HIGH/MEDIUM/LOW)
- Exact location (file and line numbers)
- Description of the vulnerability
- Example of how it could be exploited
- General recommendation (NO code examples or specific fixes)
- References to OWASP or CVE if applicable

Code Diff:
{code_diff}

Return findings in JSON format:
{{
    "findings": [
        {{
            "severity": "HIGH",
            "type": "security",
            "title": "Brief title",
            "description": "Detailed description",
            "location": {{
                "file_path": "path/to/file.py",
                "line_start": 10,
                "line_end": 15,
                "code_snippet": "problematic code"
            }},
            "recommendation": "General guidance on what needs to be addressed (NO code fixes)",
            "references": ["https://owasp.org/..."]
        }}
    ],
    "summary": "Overall security assessment"
}}"""

PERFORMANCE_ANALYSIS_PROMPT = """Analyze the following code diff for performance issues:

Focus on:
1. **N+1 Query Problem**: Check for repeated database queries in loops
2. **Inefficient Algorithms**: Look for O(n²) or worse complexity
3. **Missing Indexes**: Database queries without proper indexes
4. **Large Data Loading**: Loading entire datasets into memory
5. **Unnecessary I/O**: Redundant file reads/writes
6. **String Concatenation**: Using + instead of join() for strings
7. **Missing Caching**: Repeated expensive computations
8. **Synchronous Blocking**: Blocking I/O that could be async
9. **Memory Leaks**: Objects not being garbage collected
10. **Resource Management**: Missing connection pooling, file handles not closed

For each issue found, provide:
- Severity based on performance impact
- Location in code
- Description of the performance bottleneck
- Estimated performance impact
- General optimization recommendation (NO code examples)
- Complexity analysis (Big O notation)

Code Diff:
{code_diff}

Return findings in JSON format with the same structure as security analysis."""

BEST_PRACTICES_PROMPT = """Analyze the following code diff for adherence to best practices:

Focus on:
1. **Naming Conventions**: Check for clear, descriptive names
2. **Code Structure**: Look for proper organization and modularity
3. **Error Handling**: Verify comprehensive try/except blocks
4. **Logging**: Check for appropriate logging statements
5. **Type Hints**: Verify presence and correctness of type annotations
6. **Function Length**: Check for overly long functions (>50 lines)
7. **Code Duplication**: Look for repeated code (DRY principle)
8. **Magic Numbers**: Check for hardcoded values without constants
9. **Comments**: Verify code is self-documenting or well-commented
10. **SOLID Principles**: Check for violations of SOLID principles
11. **Code Smells**: Look for common anti-patterns
12. **PEP 8 Compliance**: Check Python style guide adherence

For each issue found, provide:
- Severity (typically MEDIUM or LOW for style issues)
- Location in code
- Description of the violation
- Why it's a best practice
- General recommendation (NO code examples)
- Reference to style guide or principle

Code Diff:
{code_diff}

Return findings in JSON format with the same structure."""

BUGS_ANALYSIS_PROMPT = """Analyze the following code diff for potential bugs and logic errors:

Focus on:
1. **Null/None Checks**: Missing null pointer checks
2. **Off-by-One Errors**: Array/list indexing issues
3. **Type Errors**: Incorrect type usage or conversions
4. **Edge Cases**: Missing handling of empty inputs, zeros, negatives
5. **Race Conditions**: Concurrency issues in threaded code
6. **Resource Leaks**: Files, connections, or memory not released
7. **Infinite Loops**: Loops without proper termination conditions
8. **Exception Handling**: Catching wrong exceptions or swallowing errors
9. **Logic Errors**: Incorrect boolean logic, wrong operators
10. **State Management**: Inconsistent object state
11. **Division by Zero**: Missing zero checks in division
12. **Integer Overflow**: Potential overflow in calculations

For each issue found, provide:
- Severity based on likelihood and impact
- Location in code
- Description of the bug
- How it could manifest
- Example input that triggers the bug
- General recommendation on what needs to be fixed (NO code examples)

Code Diff:
{code_diff}

Return findings in JSON format with the same structure."""

MINIMAL_REVIEW_PROMPT = """Review code changes - FOCUS ONLY ON CRITICAL ISSUES:

**PRIORITY 1 - CRITICAL SECURITY**:
- SQL Injection, XSS, Command Injection
- Hardcoded secrets (passwords, API keys, tokens)
- Insecure eval()/exec()
- Path traversal vulnerabilities

**PRIORITY 2 - HIGH SEVERITY BUGS**:
- Null pointer errors that will crash
- Infinite loops
- Data loss scenarios

Code Diff:
{code_diff}

**RESPONSE RULES**:
- Report ONLY CRITICAL and HIGH severity issues
- Skip medium/low severity issues
- Keep descriptions concise (1-2 sentences max)
- Do NOT provide code fixes or examples

**CRITICAL JSON FORMATTING RULES - YOU MUST FOLLOW THESE EXACTLY**:
1. Return ONLY valid JSON - no markdown code blocks, no extra text
2. All string values MUST be on a SINGLE LINE - NO line breaks inside strings
3. Keep descriptions brief (max 100 characters)
4. Do NOT include example_fix or code solutions

**REQUIRED JSON FORMAT**:
{{
    "findings": [
        {{
            "severity": "CRITICAL",
            "type": "security",
            "title": "Brief title",
            "description": "Single line description, no line breaks",
            "location": {{
                "file_path": "file.py",
                "line_start": 5,
                "code_snippet": "problematic code on single line"
            }},
            "recommendation": "Single line recommendation on what to address (NO code)",
            "references": []
        }}
    ],
    "summary": "Brief summary on single line"
}}

If no CRITICAL/HIGH issues: {{"findings": [], "summary": "No critical issues found"}}

Return ONLY the JSON object. Do NOT wrap in ```json```. Start with {{ and end with }}."""

GENERAL_REVIEW_PROMPT = """Review the following code changes comprehensively:

Analyze for:
1. **Security Vulnerabilities**: SQL injection, XSS, hardcoded secrets, command injection, insecure eval()
2. **Performance Issues**: N+1 queries, inefficient algorithms, missing caching
3. **Best Practices Violations**: Naming, error handling, code organization
4. **Potential Bugs**: Null checks, edge cases, logic errors
5. **Code Quality**: Maintainability, readability, testing coverage

Code Diff:
{code_diff}

**CRITICAL JSON FORMATTING RULES**:
1. Return ONLY valid JSON - no extra text before or after
2. Use double quotes (") for all strings
3. Escape special characters: \\n for newlines, \\\\ for backslashes, \\" for quotes
4. Do NOT include actual newlines inside string values
5. Do NOT include code examples or fixes

**REQUIRED JSON FORMAT**:
```json
{{
    "findings": [
        {{
            "severity": "CRITICAL",
            "type": "security",
            "title": "SQL Injection Vulnerability",
            "description": "User input is concatenated directly into SQL query without sanitization, allowing attackers to inject malicious SQL.",
            "location": {{
                "file_path": "auth.py",
                "line_start": 5,
                "line_end": 5,
                "code_snippet": "query = \\"SELECT * FROM users WHERE username='\\" + username + \\"'\\""
            }},
            "recommendation": "Use parameterized queries or an ORM to prevent SQL injection",
            "references": ["https://owasp.org/www-community/attacks/SQL_Injection"]
        }}
    ],
    "summary": "Found critical security vulnerabilities that must be fixed."
}}
```

If no issues found:
```json
{{
    "findings": [],
    "summary": "Code looks good. No significant issues found."
}}
```

Return ONLY the JSON object, nothing else."""

AUTO_FIX_SYSTEM_PROMPT = """You are an expert software engineer and code reviewer. \
Your job is to find every bug, security issue, performance problem, and bad practice \
in the code changes provided AND give a concrete, working fix for each one. \
You MUST always include specific replacement code — never give vague advice."""

AUTO_FIX_PROMPT = """Analyze the following code diff and find ALL issues across every category. \
For every issue you find, show the broken code and the fixed replacement.

Look for issues in ALL of these categories:

**Security**
- SQL Injection, XSS, Command Injection, Path Traversal
- Hardcoded secrets (passwords, API keys, tokens)
- Broken auth/authorization, insecure deserialization
- Sensitive data exposure, weak cryptography (MD5, SHA1)

**Bugs & Logic Errors**
- Null/None pointer dereferences, missing error handling
- Off-by-one errors, wrong operators, incorrect conditionals
- Unhandled exceptions, swallowed errors
- Race conditions, incorrect state management
- Division by zero, integer overflow edge cases

**Performance**
- N+1 database queries, queries inside loops
- Loading entire datasets into memory unnecessarily
- Blocking I/O in async code, missing connection pooling
- Repeated expensive computation that should be cached
- Inefficient algorithms (O(n²) where O(n) is possible)

**Code Quality & Best Practices**
- Functions doing too many things (>20 lines, unclear purpose)
- Duplicated logic that should be extracted
- Magic numbers/strings with no named constant
- Missing input validation at system boundaries
- Bare `except` clauses, catching `Exception` too broadly

Code Diff:
{code_diff}

---

Format your response in clean Markdown. For each issue use exactly this structure:

### [SEVERITY EMOJI] [SEVERITY] — [Category] — [Short Title]

**File:** `path/to/file` (line X)

**Buggy Code:**
```
[the problematic lines from the diff]
```

**Problem:**
[One sentence: what is wrong and why it matters]

**Fix:**
```
[the corrected replacement code]
```

**Why this works:**
[One sentence: what the fix does differently]

---

Severity levels:
- 🔴 **CRITICAL** — will crash, data loss, or exploitable right now
- 🟠 **HIGH** — serious bug or security risk, must fix before merge
- 🟡 **MEDIUM** — incorrect behaviour or notable risk under certain conditions
- 🟢 **LOW** — code quality or minor improvement

Order issues by severity (CRITICAL first). \
If a category has no issues, skip it silently. \
If the diff is clean, say so in one sentence."""


SECURITY_FIX_SYSTEM_PROMPT = """You are an expert security engineer and penetration tester. \
Your job is to identify security vulnerabilities in code changes AND provide concrete, working fixes for each one. \
Unlike a regular code reviewer, you MUST always provide specific code examples that solve the problem."""

SECURITY_FIX_PROMPT = """Analyze the following code diff for security vulnerabilities. \
For every issue you find, provide both a clear explanation AND a concrete fix with code.

Look for:
1. **SQL Injection** — unsanitized user input in queries
2. **XSS (Cross-Site Scripting)** — unescaped output in HTML/JS
3. **Hardcoded Secrets** — API keys, passwords, tokens in source
4. **Command Injection** — user input passed to shell/exec
5. **Path Traversal** — file system access without validation
6. **Broken Authentication/Authorization** — missing access controls
7. **Insecure Deserialization** — unsafe object loading (pickle, yaml.load, etc.)
8. **CSRF** — missing tokens on state-changing endpoints
9. **Sensitive Data Exposure** — logging or storing PII/credentials
10. **Weak Cryptography** — MD5, SHA1, ECB mode, hardcoded IVs

Code Diff:
{code_diff}

---

Format your entire response in clean Markdown. For each vulnerability use this structure:

### 🔴 [SEVERITY] — [Vulnerability Title]

**File:** `path/to/file.py` (line X)

**Vulnerable Code:**
```
[show the problematic lines]
```

**Why It's Dangerous:**
[1–2 sentences on the real-world risk]

**Fix:**
```
[concrete replacement code]
```

**Explanation:**
[Why the fix works and what changed]

**Reference:** [OWASP link if applicable]

---

Use these severity labels:
- 🔴 **CRITICAL** — exploitable right now, immediate risk
- 🟠 **HIGH** — serious risk, fix before merging
- 🟡 **MEDIUM** — should be fixed soon
- 🟢 **LOW** — minor hardening recommendation

If no security issues are found, say so clearly and briefly explain why the code looks safe."""


# Prompt templates dictionary
PROMPTS: Dict[str, str] = {
    "security": SECURITY_ANALYSIS_PROMPT,
    "performance": PERFORMANCE_ANALYSIS_PROMPT,
    "best_practices": BEST_PRACTICES_PROMPT,
    "bugs": BUGS_ANALYSIS_PROMPT,
    "general": GENERAL_REVIEW_PROMPT,
    "minimal": MINIMAL_REVIEW_PROMPT,
}


def get_analysis_prompt(analysis_type: str) -> str:
    """
    Get prompt template for a specific analysis type.

    Args:
        analysis_type: Type of analysis (security, performance, best_practices, bugs, general, minimal)

    Returns:
        Prompt template string

    Raises:
        ValueError: If analysis_type is not supported
    """
    if analysis_type not in PROMPTS:
        valid_types = ", ".join(PROMPTS.keys())
        raise ValueError(
            f"Invalid analysis type: {analysis_type}. Valid types: {valid_types}"
        )
    return PROMPTS[analysis_type]


def format_security_prompt(code_diff: str) -> str:
    """Format security analysis prompt."""
    return SECURITY_ANALYSIS_PROMPT.format(code_diff=code_diff)


def format_performance_prompt(code_diff: str) -> str:
    """Format performance analysis prompt."""
    return PERFORMANCE_ANALYSIS_PROMPT.format(code_diff=code_diff)


def format_best_practices_prompt(code_diff: str) -> str:
    """Format best practices analysis prompt."""
    return BEST_PRACTICES_PROMPT.format(code_diff=code_diff)


def format_bugs_prompt(code_diff: str) -> str:
    """Format bugs analysis prompt."""
    return BUGS_ANALYSIS_PROMPT.format(code_diff=code_diff)


def format_general_prompt(code_diff: str) -> str:
    """Format general review prompt."""
    return GENERAL_REVIEW_PROMPT.format(code_diff=code_diff)


def format_minimal_prompt(code_diff: str) -> str:
    """Format minimal review prompt (CRITICAL/HIGH only)."""
    return MINIMAL_REVIEW_PROMPT.format(code_diff=code_diff)


def format_security_fix_prompt(code_diff: str) -> str:
    """Format security fix prompt (finds vulnerabilities AND provides concrete fixes)."""
    return SECURITY_FIX_PROMPT.format(code_diff=code_diff)


def format_auto_fix_prompt(code_diff: str) -> str:
    """Format auto-fix prompt (finds ALL issues across every category AND provides fixes)."""
    return AUTO_FIX_PROMPT.format(code_diff=code_diff)
