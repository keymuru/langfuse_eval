# Langfuse Eval — AI Chat Application with Evaluation Workflows

A full-stack AI chat application built with **React** (frontend) and **Django + DRF** (backend), using the **GitHub Copilot SDK** for all LLM calls, with **Langfuse** providing end-to-end tracing, observability, and evaluation workflows.

## Architecture

```
React (Vite, port 3001) → Django DRF (port 8000) → GitHub Copilot SDK → LLM Providers
                                                  → Langfuse (self-hosted, port 3000)
```

All LLM interactions — interactive chat, streaming, tool calling, eval runs, and LLM Judge scoring — go through the **GitHub Copilot SDK** via a singleton `CopilotClient` with session-based streaming (`copilot_service.py`).

**Chat flow:** User message → `CopilotClient.create_session()` → Copilot SDK handles model routing, tool execution, and streaming → SSE back to frontend.

**Auth:** GitHub personal access token with Copilot subscription (`COPILOT_GITHUB_TOKEN`).

### Tool Calling

Tools are defined using the Copilot SDK's `@define_tool` decorator (`copilot_tools.py`):

- `calculate` — evaluate math expressions
- `get_current_time` — current UTC date/time
- `web_search` — Tavily API search (with mock fallback)
- `execute_python` — sandboxed Python execution

All tool calls are automatically traced via Langfuse's `@observe` decorator.

## Features

- **ChatGPT-like UI** with SSE streaming
- **Multiple AI agents**: General Chat, Web Search, Code Execution, RAG
- **GitHub Copilot SDK** for all LLM calls with tool calling support
- **Langfuse integration**: end-to-end tracing, prompt management, evaluations
- **Evaluation system**: datasets, eval runs, scoring, re-run traces, version comparison
- **CI/CD evaluation pipeline** with regression gating

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 18+
- Docker & Docker Compose (for self-hosted Langfuse)
- A GitHub Copilot subscription

### 1. Start Langfuse (self-hosted)

```bash
cd langfuse
docker compose up -d
# Wait ~1 min for services to start, then visit http://localhost:3000
# Create an account and generate API keys (Settings → API Keys)
```

### 2. Configure Environment

```bash
cp .env.example .env
# Edit .env with your keys:
```

**Minimum required:** Langfuse keys + GitHub Copilot token:

```bash
COPILOT_GITHUB_TOKEN=ghp-your-token
LANGFUSE_SECRET_KEY=sk-lf-...
LANGFUSE_PUBLIC_KEY=pk-lf-...
```

### 3. Start the Backend (port 8000)

```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver 8000
```

### 4. Start the Frontend (port 3001)

```bash
cd frontend
npm install
npm run dev
```

### Access

| Service | URL |
|---------|-----|
| Frontend (Chat + Eval Dashboard) | http://localhost:3001 |
| Backend API | http://localhost:8000 |
| Langfuse UI | http://localhost:3000 |

## Project Structure

```
langfuse_eval/
├── frontend/                # React + Vite UI
│   └── src/
│       ├── components/chat/       # Chat UI components
│       └── components/eval/       # Evaluation dashboard
├── backend/                 # Django + DRF API
│   ├── chat/
│   │   ├── copilot_service.py     # Copilot SDK client & session management
│   │   ├── copilot_tools.py       # @define_tool definitions
│   │   └── views.py               # SSE streaming endpoint
│   ├── agents/              # AI agent configurations
│   ├── tracing/             # Langfuse tracing (middleware, decorators)
│   └── evaluation/          # Datasets, eval runs, evaluators
├── langfuse/                # Self-hosted Langfuse docker-compose
└── .env                     # Environment variables
```

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `COPILOT_GITHUB_TOKEN` | Yes | GitHub token with Copilot access |
| `COPILOT_DEFAULT_MODEL` | No | Model for Copilot sessions (default: `gpt-4o`) |
| `LANGFUSE_SECRET_KEY` | Yes | Langfuse API secret key |
| `LANGFUSE_PUBLIC_KEY` | Yes | Langfuse API public key |
| `LANGFUSE_HOST` | Yes | Langfuse URL (default: `http://localhost:3000`) |
| `TAVILY_API_KEY` | No | Enables real web search (mock results without it) |

## Evaluation Workflows

1. **Create datasets** — manually or import from production traces
2. **Run evaluations** — execute agents on datasets with configurable model/prompt
3. **Score outputs** — LLM Judge, exact match, contains, length evaluators
4. **Re-run traces** — replay production traces with new prompt/model versions
5. **Compare versions** — side-by-side comparison with regression detection
6. **CI/CD gating** — automated pass/fail based on score thresholds
7. **SDK Experiments** — use `langfuse.run_experiment()` with automatic tracing & dataset run linking
8. **Trigger from Langfuse UI** — webhook-based Custom Experiment trigger (see below)

### Trigger SDK Experiments from Langfuse UI

You can trigger experiments directly from the Langfuse UI so that dataset items flow through your actual application code:

1. **Configure the webhook** in Langfuse:
   - Go to **Datasets → your dataset → Start Experiment → ⚡ Custom Experiment**
   - Set the URL to: `http://django-proxy/api/eval/webhook/experiment/`
     > **Why `django-proxy`?** Langfuse only allows webhook URLs on ports 80/443.
     > The `django-proxy` nginx container (added to `langfuse/docker-compose.yml`)
     > lives in the same Docker network and forwards requests on port 80 to your
     > Django backend at `host.docker.internal:8000`. No source patching or sudo needed.
   - Set default config (sent as the `payload`):
     ```json
     {
       "agent_id": "general_chat",
       "model": "gpt-4.1",
       "evaluators": ["contains", "length"]
     }
     ```

2. **Trigger a run**: Click **Run** in the Langfuse UI. Langfuse sends the dataset metadata + your config to the webhook, which runs `langfuse.run_experiment()` against your real application logic.

3. **View results**: The experiment run appears in **Datasets → Runs** with traces, scores, and side-by-side comparison.

You can also trigger via API:
```bash
curl -X POST http://localhost:8000/api/eval/experiment/ \
  -H "Content-Type: application/json" \
  -d '{"dataset_name": "my-dataset", "agent_id": "general_chat", "model": "gpt-4.1"}'
```

## Tech Stack

| Layer | Stack |
|-------|-------|
| Frontend | React 19, TypeScript, Vite, TailwindCSS, Recharts |
| Backend | Django 5, DRF, asyncio SSE |
| LLM | GitHub Copilot SDK (`github-copilot-sdk`) |
| Observability | Langfuse (self-hosted via Docker) |
| Search | Tavily API |
| Database | SQLite (dev) |
