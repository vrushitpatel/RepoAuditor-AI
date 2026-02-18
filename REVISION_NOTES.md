# RepoAuditor AI - Code Revision Notes
*Quick reference guide for interview preparation*

---

## 1. app/main.py - Application Entry Point

**Purpose:** FastAPI application setup and initialization

### Key Concepts:
- **Lifespan:** Mechanism for defining startup and shutdown logic
- Creates FastAPI app instance
- Adds CORS middleware
- Includes GitHub webhook router

### Endpoints:
- `/health` - Returns status of all app configurations
- `/webhooks/metrics` - Shows webhook processing metrics
- `/webhooks/github` - GitHub webhook receiver
- `/docs` - Swagger API documentation
- `/redoc` - ReDoc API documentation

### Main Function:
Can be run via:
- `python app/main.py`
- `uvicorn app.main:app --reload --host 0.0.0.0 --port 8000`

---

## 2. app/config.py - Configuration Management

**Purpose:** Type-safe configuration using Pydantic Settings

### Configuration Groups:

#### GitHubAppSettings
- Loads from env variables with `GITHUB_` prefix
- Required: `app_id`, `private_key_path`, `webhook_secret`
- Optional: `installation_id`
- Validates private key file exists
- Property `private_key` reads file content

#### GeminiAPISettings
- Prefix: `GEMINI_`
- Required: `api_key`
- Defaults: `model_name="gemini-2.5-flash"`, `temperature=0.2`, `max_tokens=8192`
- Validates API key starts with "AIza"

#### JIRASettings
- Prefix: `JIRA_`
- Optional fields: `base_url`, `email`, `api_token`, `default_project_key`
- Property `enabled` checks if all required fields are set

#### ServerSettings
- Defaults: `host="0.0.0.0"`, `port=8000`, `debug=False`, `log_level="info"`
- Validates port range and log level

#### FeaturesSettings
- Feature flags: `enable_caching`, `cache_ttl_seconds`, `rate_limit_per_hour`
- Limits: `max_files_per_review=50`, `review_timeout_seconds=300`

### Main Settings Class:
- Aggregates all configuration groups
- Loaded from environment variables and .env file
- Cached using `@lru_cache` via `get_settings()`

---

## 3. app/webhooks/github.py - Webhook Event Handler

**Purpose:** Receives and processes GitHub webhook events

### Router Setup:
- Prefix: `/webhooks`
- Includes metrics counter for tracking events

### Main Endpoint: `POST /webhooks/github`

**Flow:**
1. Receives webhook with headers: `X-GitHub-Event`, `X-Hub-Signature-256`
2. Verifies webhook signature using `verify_github_signature()`
3. Parses JSON payload
4. Routes to appropriate handler based on event type
5. Returns 200 OK immediately (processing happens in background)

### Event Handlers:

#### `handle_pull_request_event()`
- Triggers on: `opened`, `synchronize`, `reopened`
- Checks for duplicate reviews using cache
- Adds review task to background tasks
- Calls: `execute_workflow_from_webhook()`

#### `handle_issue_comment_event()`
- Processes PR comments containing commands
- Extracts command using `extract_command()`
- Routes to `process_command()` which uses command router

#### `handle_review_comment_event()`
- Handles comments on specific code lines
- Currently not fully supported (warns user)

### Helper Functions:
- `extract_command()` - Extracts command from comment text using regex pattern `^/([a-zA-Z0-9_-]+)`
- `process_command()` - Routes commands via CommandRouter

### Metrics Endpoint: `GET /webhooks/metrics`
Returns counters for tracking webhook activity

---

## 4. app/workflows/code_review_workflow.py - Workflow Definition

**Purpose:** Defines LangGraph workflow for code review

### Workflow Structure (LangGraph):

**Nodes (in order):**
1. `start_node` - Initialize state
2. `fetch_pr_node` - Fetch PR details and diff from GitHub
3. `review_code_node` - AI-powered code analysis
4. `classify_severity_node` - Categorize findings
5. `post_review_node` - Post results to GitHub
6. `check_critical_node` - Check for critical issues
7. `request_approval_node` - Request manual approval (conditional)
8. `end_node` - Finalize and log metrics

### Conditional Routing:

#### `should_skip_review()`
- Routes to `end` if: no diff, no files, or error occurred
- Routes to `review_code` otherwise

#### `should_request_approval()`
- Routes to `request_approval` if critical/high severity issues found
- Routes to `end` otherwise

### Key Functions:
- `create_code_review_workflow()` - Builds workflow graph
- `compile_workflow()` - Compiles graph for execution
- `visualize_workflow()` - Returns ASCII diagram
- `get_workflow_info()` - Returns workflow metadata

---

## 5. app/workflows/executor.py - Workflow Execution

**Purpose:** Executes LangGraph workflows with error handling

### Main Functions:

#### `execute_code_review_workflow()`
**Flow:**
1. Creates initial workflow state via `create_initial_workflow_state()`
2. Validates state
3. Compiles workflow graph
4. Executes: `await workflow.ainvoke(state)`
5. Logs metrics (tokens, cost, duration, findings)
6. Caches successful review using `mark_pr_as_reviewed()`
7. Returns final state

**Returns:** WorkflowState with results or error

#### `execute_workflow_from_webhook()`
- Convenience wrapper for webhook-triggered reviews
- Extracts data from PullRequestEvent
- Calls `execute_code_review_workflow()`
- Returns dict with success/failure and metrics

#### `execute_multiple_reviews()`
- Batch processing with concurrency control
- Uses semaphore to limit concurrent executions
- Uses `asyncio.gather()` for parallel execution

### Helper Functions:
- `test_workflow_execution()` - Test with sample data
- `print_workflow_diagram()` - Print ASCII diagram
- `get_execution_summary()` - Format results for display

---

## 6. app/integrations/github_client.py - GitHub API Client

**Purpose:** Wrapper for GitHub API with authentication and retry logic

### Key Features:
- Automatic token management and refresh
- Exponential backoff retry via `@retry` decorator
- Caches GitHub client instances per installation

### Main Methods:

#### `_get_installation_client(installation_id)`
- Returns authenticated GitHub client
- Caches clients and checks token validity
- Auto-refreshes expired tokens

#### `get_pr_details(repo_name, pr_number, installation_id)`
**Returns:** Dict with PR details including:
- Basic info: number, title, body, state, author
- Refs: head_ref, base_ref, head_sha, base_sha
- Stats: additions, deletions, changed_files, commits
- Files: List of changed files with patches

#### `get_pr_diff(repo_name, pr_number, installation_id)`
- Returns unified diff as string
- Uses GitHub API with Accept header: `application/vnd.github.v3.diff`

#### `post_pr_comment(repo_name, pr_number, body, installation_id)`
- Posts comment on PR
- Supports Markdown formatting

#### `get_file_contents(repo_name, path, ref, installation_id)`
- Fetches file content from repository
- Decodes base64 content to UTF-8 string

#### `update_commit_status(repo_name, sha, state, description, installation_id)`
- Updates commit status (check run)
- States: `pending`, `success`, `error`, `failure`

### Legacy Methods (backward compatibility):
- `get_pull_request()`, `get_pull_request_files()`, `create_review()`, etc.

---

## 7. app/integrations/gemini_client.py - AI Client

**Purpose:** Google Gemini API client for code analysis

### Initialization:
- Takes `model_config` or creates default based on `use_flash` parameter
- Flash: Faster, cheaper (`gemini-2.5-flash`)
- Pro: More capable (`gemini-1.5-pro-latest`)
- Tracks token usage and costs

### Main Methods:

#### `analyze_code(code_diff, analysis_type)`
**Analysis Types:**
- `security` - Security vulnerabilities
- `performance` - Performance issues
- `best_practices` - Code quality
- `bugs` - Bug risks
- `general` - Comprehensive review
- `minimal` - Quick review

**Flow:**
1. Selects appropriate prompt based on analysis type
2. Creates messages: `[SystemMessage, HumanMessage]`
3. Invokes model: `await self.model.ainvoke(messages)`
4. Parses JSON response using `_extract_json()`
5. Creates ReviewAnalysis object with findings
6. Updates cost and token tracking

**Returns:** `ReviewAnalysis` with findings, summary, tokens, cost

#### `generate_text(prompt, system_message)`
- General-purpose text generation
- Returns `ExplanationResponse` with text, tokens, cost

### Helper Methods:
- `_extract_json()` - Extracts JSON from markdown code blocks
- `_fix_json_string()` - Fixes common JSON formatting issues

---

## 8. app/commands/router.py - Command Router

**Purpose:** Routes PR commands to appropriate agents

### CommandRouter Class:

#### Key Properties:
- `agents`: Dict[str, BaseAgent] - Registered command handlers
- `patterns`: Dict[Pattern, str] - Regex patterns for command matching

#### `register(command, agent, pattern=None)`
- Registers agent for a command
- Creates regex pattern (default: `^/?{command}\b`)
- Stores in agents dict and patterns dict

#### `match_command(text)`
- Matches comment text against patterns
- Returns tuple: `(command_name, command_args)`
- Example: `/explain app/main.py` → `("explain", "app/main.py")`

#### `route(event: IssueCommentEvent)`
**Flow:**
1. Extracts comment body
2. Matches command using `match_command()`
3. Gets agent from registry
4. Calls `_execute_agent()` to process

#### `_execute_agent(event, agent, command_name, command_args)`
**Flow:**
1. Fetches PR details
2. Creates `AgentContext` with all necessary data
3. Executes: `response = await agent.handle(context)`
4. Adds metadata footer (tokens, cost, duration)
5. Posts response to GitHub

### Helper Methods:
- `_add_metadata_footer()` - Appends generation metadata
- `_post_response()` - Posts message to PR
- `_post_unknown_command_error()` - Error for unrecognized commands
- `list_commands()` - Returns all registered commands

---

## 9. app/agents/base_agent.py - Agent Base Class

**Purpose:** Abstract base class for all command agents

### AgentContext (Dataclass):
**Contains:**
- GitHub context: `github_client`, `repo_name`, `pr_number`, `installation_id`
- PR details: `pr_title`, `pr_description`, `pr_author`, `head_sha`, `base_sha`
- Command context: `command`, `command_args`, `commenter`, `comment_id`
- Optional: `gemini_client`, `metadata`

### AgentResponse (Dataclass):
- `success`: bool
- `message`: str (Markdown formatted)
- `metadata`: Dict (tokens, cost, etc.)

### BaseAgent (Abstract Class):

#### Required Method:
```python
async def handle(context: AgentContext) -> AgentResponse
```

#### Helper Methods:
- `log_start(context)` - Log execution start
- `log_success(context, metadata)` - Log success
- `log_error(context, error)` - Log error
- `create_error_response(error)` - Create standardized error response

### SimpleAgent:
- Subclass for simple commands
- Uses template response (no async processing)
- Example: `/help` command

---

## 10. app/agents/review_agent_wrapper.py - Review Agent

**Purpose:** Wrapper for code review workflow

### ReviewAgentWrapper:
- Extends `BaseAgent`
- Name: "ReviewAgent"
- Description: "Performs comprehensive AI-powered code review"

### `handle(context)` Method:
**Flow:**
1. Calls `execute_code_review_workflow()` with context data
2. Checks for errors in result
3. Extracts findings count and metadata
4. Formats response message
5. Returns AgentResponse with success status

**Response includes:**
- Findings count
- Files analyzed
- Analysis time
- Metadata: tokens, cost, model name

---

## 11. app/agents/explainer_agent_wrapper.py - Explainer Agent

**Purpose:** Explains code changes using AI

### ExplainerAgentWrapper:
- Extends `BaseAgent`
- Name: "ExplainerAgent"
- Description: "Explains code changes with AI-powered insights"

### `handle(context)` Method:

**Supports:**
- `/explain` → Explain entire PR diff
- `/explain <file>` → Explain specific file
- `/explain <file>:<target>` → Explain function/class

**Flow:**
1. Initializes GeminiClient if not provided
2. Creates OriginalExplainerAgent instance
3. Determines what to explain based on `command_args`
4. Calls either:
   - `explainer.explain_from_reference()` (specific file/function)
   - `explainer.explain_pr_diff()` (entire PR)
5. Builds metadata with tokens and cost
6. Returns AgentResponse with explanation

---

## 12. app/agents/state.py - Workflow State Management

**Purpose:** State definitions and helpers for LangGraph workflows

### WorkflowState (TypedDict):
**Fields:**
- `pr_data`: Dict with repo_name, pr_number, diff, files
- `review_results`: List of findings
- `current_step`: Current workflow step
- `error`: Optional error message
- `metadata`: Tracking data (timestamps, costs, tokens)

### Helper Functions:

#### `create_initial_workflow_state(repo_name, pr_number, diff, files, **extra)`
- Creates new WorkflowState
- Initializes metadata with timestamps and counters

#### `update_state(state, **kwargs)`
- Immutable state update using deepcopy
- Updates timestamp automatically

#### `add_review_finding(state, finding)`
- Adds finding to review_results immutably

#### `set_error(state, error_message)`
- Sets error and updates step to "failed"

#### `update_metadata(state, cost_usd, tokens, model_call, **extra)`
- Updates cumulative metadata (costs, tokens, call counts)

### Validation Functions:
- `validate_workflow_state(state)` - Checks required fields
- `validate_pr_data(pr_data)` - Validates PR structure
- `validate_finding(finding)` - Validates finding structure

---

## 13. app/models/webhook_events.py - Pydantic Models

**Purpose:** Type-safe models for GitHub webhook events

### Core Models:

#### User
- Fields: `login`, `id`, `type`

#### Repository
- Fields: `id`, `name`, `full_name`, `private`, `owner`, `html_url`, `default_branch`

#### PullRequest
- Basic: `id`, `number`, `title`, `body`, `state`, `user`
- Refs: `head`, `base` (dicts with sha, ref)
- URLs: `html_url`, `diff_url`
- Stats: `commits`, `additions`, `deletions`, `changed_files`

#### Installation
- Fields: `id`, `account` (optional)

### Event Models:

#### PullRequestEvent
- Triggered on PR actions: opened, synchronize, reopened, closed
- Fields: `action`, `number`, `pull_request`, `repository`, `installation`, `sender`

#### IssueCommentEvent
- Triggered when comment is created/edited/deleted
- Fields: `action`, `issue`, `comment`, `repository`, `installation`, `sender`
- `issue.pull_request` is present if comment is on PR

#### PullRequestReviewCommentEvent
- Triggered when comment on PR diff is created
- Fields: `action`, `comment`, `pull_request`, `repository`, `installation`, `sender`
- Comment includes: `path`, `line`, `position`, `diff_hunk`

### Additional Models:
- `FileChange` - Represents changed file with patch
- `ReviewComment` - Code review comment with position
- `ReviewResult` - AI review results

---

## Application Flow Summary

### PR Review Flow (Automatic):
1. GitHub webhook → `handle_github_webhook()`
2. Signature verified → `verify_github_signature()`
3. Event routed → `handle_pull_request_event()`
4. Background task → `execute_workflow_from_webhook()`
5. Workflow executes → `execute_code_review_workflow()`
6. LangGraph workflow runs through nodes:
   - start → fetch_pr → review_code → classify_severity → post_review → check_critical → end
7. Results posted to GitHub PR

### Command Flow (User-triggered):
1. User comments `/explain` on PR
2. Webhook → `handle_issue_comment_event()`
3. Command extracted → `extract_command()`
4. Router processes → `router.route(event)`
5. Command matched → `match_command()`
6. Agent executed → `agent.handle(context)`
7. Response posted to PR

### Key Technologies:
- **FastAPI** - Web framework
- **Pydantic** - Data validation and settings
- **LangGraph** - Workflow orchestration
- **PyGithub** - GitHub API interaction
- **LangChain + Google Gemini** - AI analysis
- **Python asyncio** - Async/await for concurrency

---

*End of Revision Notes*
