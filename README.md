<div align="center">

# 🔍 RepoAuditor AI

**An AI-powered GitHub code review bot that automatically reviews pull requests, explains code changes, detects security issues, generates CI/CD pipelines, and creates JIRA tickets — all powered by Google Gemini and LangGraph.**

[![Python](https://img.shields.io/badge/Python-3.11+-blue?logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-green?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![LangGraph](https://img.shields.io/badge/LangGraph-0.2+-purple?logo=langchain&logoColor=white)](https://langchain-ai.github.io/langgraph)
[![Gemini](https://img.shields.io/badge/Gemini-2.5_Flash-orange?logo=google&logoColor=white)](https://ai.google.dev)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

</div>

---

## ✨ What is RepoAuditor AI?

RepoAuditor AI is a **GitHub App** that integrates with your repositories and uses AI to automatically review every pull request. Just install it, open a PR, and get intelligent feedback directly in your GitHub comments — no manual triggering required.

Beyond automatic reviews, your team can trigger powerful on-demand commands directly from PR comments to get explanations, generate CI pipelines, or file JIRA tickets.

---

## 🚀 Features

- 🤖 **Automatic PR Reviews** — Every new PR is automatically analyzed by Gemini AI
- 🔎 **Code Explanation** — Explain the entire PR, a specific file, or a single function
- 🛡️ **Security Analysis** — Detects vulnerabilities with severity classification
- ⚡ **CI/CD Generation** — Auto-generates GitHub Actions workflows for your project
- 🎫 **JIRA Integration** — Create tickets from review findings with one command
- 🔀 **LangGraph Orchestration** — Multi-node workflow with conditional routing
- 📦 **No Database Required** — Stateless, file-based design with zero infrastructure dependencies
- 🐳 **Docker Ready** — Deploy anywhere with a single command

---

## 🤖 Available Commands

Type these commands in any PR comment to trigger on-demand analysis:

| Command | Description | Example |
|---|---|---|
| `/help` | Show all available commands and usage | `/help` |
| `/ask <question>` | Ask any question about this PR's changes | `/ask Does this affect auth?` |
| `/review` | Run a comprehensive AI code review | `/review` |
| `/explain` | Explain the entire PR diff | `/explain` |
| `/explain <file>` | Explain a specific file | `/explain app/main.py` |
| `/explain <file>:<target>` | Explain a function or class | `/explain app/main.py:MyClass` |
| `/generate-ci` | Generate a full GitHub Actions workflow | `/generate-ci` |
| `/generate-ci <type>` | Generate a specific workflow type | `/generate-ci test` |
| `/auto-fix` | Find ALL issues (security, bugs, performance, quality) and get a fix for each | `/auto-fix` |
| `/fix-security-issues` | Scan for security vulnerabilities and get concrete fixes | `/fix-security-issues` |
| `/jira` | Create a JIRA ticket for the top finding | `/jira` |
| `/jira <options>` | Create a ticket with custom options | `/jira #2 TECH P1` |
| `/jira-all` | Create one JIRA ticket with all findings | `/jira-all` |

### `/generate-ci` Types

| Type | Description |
|---|---|
| `all` | Full CI/CD pipeline (test + lint + build + deploy) |
| `test` | Test runner workflow |
| `lint` | Linting and code quality workflow |
| `build` | Build and publish workflow |
| `deploy` | Deployment workflow |

---

## 🏗️ Architecture

RepoAuditor AI uses an **event-driven, multi-agent architecture** powered by LangGraph:

```
GitHub PR/Comment
       │
       ▼ Webhook (POST /webhooks/github)
┌──────────────────┐
│   FastAPI App    │  ◄── Signature verified, async background processing
└──────┬───────────┘
       │
       ├── PR Opened/Updated ──► LangGraph Workflow
       │                              │
       │                    ┌─────────▼─────────┐
       │                    │   1. fetch_pr      │  ← Pull diff from GitHub
       │                    │   2. review_code   │  ← Gemini AI analysis
       │                    │   3. classify      │  ← Severity levels
       │                    │   4. post_review   │  ← Comment on PR
       │                    │   5. check_critical│  ← Flag blockers
       │                    │   6. request_approval (if critical)
       │                    └───────────────────┘
       │
       └── PR Comment ──────► Command Router
                                    │
                          ┌─────────▼──────────┐
                          │  /help  → HelpAgent │
                          │  /review → ReviewAgent
                          │  /explain → ExplainerAgent
                          │  /generate-ci → CICDAgent
                          │  /jira → JiraHandler
                          │  /jira-all → JiraAllHandler
                          └────────────────────┘
```

### 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| **Web Framework** | [FastAPI](https://fastapi.tiangolo.com) + Uvicorn |
| **AI Model** | [Google Gemini 2.5 Flash](https://ai.google.dev) |
| **Orchestration** | [LangGraph](https://langchain-ai.github.io/langgraph) |
| **GitHub API** | [PyGithub](https://pygithub.readthedocs.io) |
| **Data Validation** | [Pydantic v2](https://docs.pydantic.dev) |
| **Auth** | PyJWT + Cryptography |
| **Testing** | Pytest + pytest-asyncio |
| **Code Quality** | Black + Ruff + Mypy |

---

## 📋 Prerequisites

- Python **3.11** or higher
- A **GitHub App** with webhook access
- A **Google Gemini API** key
- Docker (optional, for containerized deployment)
- A JIRA account (optional, for ticket creation)

---

## ⚡ Quick Start

### 1. Clone the Repository

```bash
git clone https://github.com/your-username/repoauditor-ai.git
cd repoauditor-ai
```

### 2. Configure Environment

```bash
cp .env.example .env
```

Edit `.env` with your credentials:

```env
# Required
GITHUB_APP_ID=123456
GITHUB_PRIVATE_KEY_PATH=./private-key.pem
GITHUB_WEBHOOK_SECRET=your_webhook_secret
GEMINI_API_KEY=your_gemini_api_key

# Optional: JIRA Integration
JIRA_BASE_URL=https://yourcompany.atlassian.net
JIRA_EMAIL=you@company.com
JIRA_API_TOKEN=your_jira_api_token
```

### 3. Install Dependencies

```bash
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -e .
```

### 4. Run the Server

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The API will be live at **`http://localhost:8000`**
- 📖 Swagger UI: `http://localhost:8000/docs`
- 📄 ReDoc: `http://localhost:8000/redoc`

### 5. Docker (Alternative)

```bash
docker-compose up --build
```

---

## 🔧 GitHub App Setup

1. Go to **GitHub → Settings → Developer settings → GitHub Apps → New GitHub App**
2. Set the **Webhook URL** to `https://your-domain.com/webhooks/github`
3. Enable these **webhook events**:
   - `Pull requests`
   - `Issue comments`
   - `Pull request review comments`
4. Set **Permissions**:
   - Repository → Contents: Read
   - Repository → Pull Requests: Read & Write
   - Repository → Issues: Read & Write (for comments)
5. Generate and download a **Private Key** (`.pem` file)
6. **Install** the app on your target repositories

> 💡 For local development, use [ngrok](https://ngrok.com) to expose your localhost:
> ```bash
> ngrok http 8000
> ```
> Then set the ngrok URL as your webhook URL in the GitHub App settings.

---

## ⚙️ Configuration Reference

### Required Variables

| Variable | Description |
|---|---|
| `GITHUB_APP_ID` | Your GitHub App's numeric ID |
| `GITHUB_PRIVATE_KEY_PATH` | Path to the downloaded `.pem` private key |
| `GITHUB_WEBHOOK_SECRET` | Secret string set in GitHub App webhook settings |
| `GEMINI_API_KEY` | API key from [Google AI Studio](https://aistudio.google.com) |

### Optional Variables

| Variable | Default | Description |
|---|---|---|
| `GEMINI_MODEL_NAME` | `gemini-2.5-flash` | Gemini model to use |
| `GEMINI_TEMPERATURE` | `0.2` | Response creativity (0.0–1.0) |
| `GEMINI_MAX_TOKENS` | `8192` | Max tokens per response |
| `JIRA_BASE_URL` | — | Your Jira instance URL |
| `JIRA_EMAIL` | — | Jira account email |
| `JIRA_API_TOKEN` | — | Jira API token |
| `JIRA_DEFAULT_PROJECT_KEY` | — | Default project for tickets |
| `HOST` | `0.0.0.0` | Server bind address |
| `PORT` | `8000` | Server port |
| `LOG_LEVEL` | `INFO` | Logging verbosity |
| `ENABLE_CACHING` | `True` | Cache review findings |
| `CACHE_TTL_SECONDS` | `3600` | Cache lifetime in seconds |
| `MAX_FILES_PER_REVIEW` | `50` | Max files to analyze per PR |
| `REVIEW_TIMEOUT_SECONDS` | `300` | Max time per review |

---

## 📁 Project Structure

```
repoauditor-ai/
├── app/
│   ├── main.py                        # FastAPI entry point & API routes
│   ├── config.py                      # Pydantic settings & configuration
│   ├── agents/                        # AI agents (one per command)
│   │   ├── base_agent.py             # Abstract base with shared utilities
│   │   ├── help_agent.py             # /help command
│   │   ├── review_agent_wrapper.py   # /review command
│   │   ├── explainer_agent_wrapper.py# /explain command
│   │   ├── cicd_agent_wrapper.py     # /generate-ci command
│   │   ├── cicd_generator.py         # CI/CD workflow generation logic
│   │   └── state.py                  # Shared workflow state (TypedDict)
│   ├── commands/                      # Command routing system
│   │   ├── router.py                 # Pattern matching & dispatch
│   │   ├── router_instance.py        # Global router singleton
│   │   └── handlers/
│   │       ├── jira_handler.py       # /jira command
│   │       └── jira_all_handler.py   # /jira-all command
│   ├── workflows/                     # LangGraph workflow definitions
│   │   ├── code_review_workflow.py   # Main 8-node review workflow
│   │   ├── executor.py               # Workflow execution engine
│   │   └── nodes/                    # Individual workflow nodes
│   ├── integrations/                  # External service clients
│   │   ├── github_client.py          # GitHub API (fetch PRs, post comments)
│   │   ├── gemini_client.py          # Google Gemini AI client
│   │   └── jira_client.py            # Jira API client
│   ├── webhooks/                      # Webhook handling
│   │   ├── github.py                 # Event routing & processing
│   │   └── signature.py              # HMAC signature verification
│   ├── models/                        # Pydantic data models
│   │   └── webhook_events.py         # GitHub webhook event schemas
│   └── utils/                         # Shared utilities
│       ├── cache.py                  # Finding cache
│       ├── rate_limiter.py           # File-based rate limiting
│       ├── retry.py                  # Retry logic
│       └── logger.py                 # Structured logging
├── data/                              # Runtime data (gitignored)
│   └── rate_limits.json              # Rate limit state
├── scripts/                           # Development & debugging tools
│   ├── check_server_status.py        # Verify server & config health
│   ├── test_jira_connection.py       # Diagnose JIRA connection issues
│   ├── clear_cache.py                # Clear cached findings
│   └── verify_finding_cache.py       # Inspect cache contents
├── tests/
│   ├── unit/                         # Unit tests
│   └── integration/                  # Integration tests
├── examples/                          # Example configurations
├── Dockerfile
├── docker-compose.yml
├── pyproject.toml
└── .env.example
```

---

## 🧪 Development

### Running Tests

```bash
pytest
```

### Code Quality

```bash
# Format
black .

# Lint
ruff check .

# Type check
mypy app/
```

### Debugging Tools

```bash
# Check server health and configuration
python scripts/check_server_status.py

# Test JIRA connection
python scripts/test_jira_connection.py

# Inspect the finding cache
python scripts/verify_finding_cache.py

# Clear cached findings
python scripts/clear_cache.py
```

---

## 🚢 Deployment

### Docker

```bash
# Build
docker build -t repoauditor-ai .

# Run
docker run -p 8000:8000 --env-file .env repoauditor-ai

# Or with Docker Compose
docker-compose up
```

### Production Tips

- 🔒 Put a reverse proxy (nginx, Traefik) in front for **HTTPS** — GitHub requires it for webhooks
- 🔑 Use a **secrets manager** (Doppler, AWS Secrets Manager, etc.) instead of `.env` files in production
- 📊 Monitor the `/health` endpoint for liveness checks
- 🛂 Review the `MAX_FILES_PER_REVIEW` and `REVIEW_TIMEOUT_SECONDS` settings for large monorepos

---

## 🤝 Contributing

Contributions are welcome! Here's how to get started:

1. **Fork** the repository
2. **Create** a feature branch: `git checkout -b feature/my-feature`
3. **Make** your changes with tests
4. **Ensure** all tests pass: `pytest`
5. **Format** your code: `black . && ruff check .`
6. **Submit** a pull request

Please open an issue first for major changes to discuss the approach.

---

## 📄 License

This project is licensed under the **MIT License** — see the [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgements

Built with:
- [LangGraph](https://langchain-ai.github.io/langgraph) — Multi-agent workflow orchestration
- [Google Gemini](https://ai.google.dev) — AI-powered code intelligence
- [FastAPI](https://fastapi.tiangolo.com) — Modern async web framework
- [PyGithub](https://pygithub.readthedocs.io) — GitHub API integration

---

<div align="center">

Made with ❤️ for developers who care about code quality

⭐ **Star this repo if you find it useful!** ⭐

</div>
