# Langfuse Eval — AI Chat Application with Evaluation Workflows

A full-stack AI chat application built with **React + CopilotKit** (frontend) and **Django + DRF** (backend), integrated with **Langfuse** for end-to-end tracing, observability, and evaluation workflows.

## Architecture

```
React (CopilotKit) → Django (DRF) → LLM Providers (OpenAI/Anthropic/Gemini)
                                   → Langfuse (self-hosted) for tracing & evals
```

## Features

- **ChatGPT-like UI** with CopilotKit SDK
- **Multiple AI agents**: General Chat, Web Search, Code Execution, RAG
- **Tool calling** with traced execution
- **Streaming responses** via SSE
- **Multi-provider LLM support** (OpenAI, Anthropic, Google Gemini)
- **Langfuse integration**: end-to-end tracing, prompt management, evaluations
- **Evaluation system**: datasets, eval runs, scoring, re-run traces, version comparison
- **CI/CD evaluation pipeline** with regression gating

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 18+
- Langfuse self-hosted instance (or cloud)

### Backend Setup

```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp ../.env.example ../.env  # Edit with your API keys
python manage.py migrate
python manage.py runserver 8000
```

### Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

### Environment Variables

Copy `.env.example` to `.env` and fill in your API keys. See the file for all required variables.

## Project Structure

```
langfuse_eval/
├── frontend/          # React + CopilotKit UI
│   └── src/
│       ├── components/chat/    # Chat UI components
│       └── components/eval/    # Evaluation dashboard
├── backend/           # Django + DRF API
│   ├── chat/          # Chat models, views, LLM providers
│   ├── agents/        # AI agent implementations
│   ├── tracing/       # Langfuse tracing integration
│   └── evaluation/    # Eval datasets, runs, scoring
└── .env.example       # Environment variable template
```

## Evaluation Workflows

1. **Create datasets** — manually or import from production traces
2. **Run evaluations** — execute agents on datasets with configurable model/prompt
3. **Score outputs** — LLM Judge, exact match, similarity, custom evaluators
4. **Re-run traces** — replay production traces with new prompt/model versions
5. **Compare versions** — side-by-side comparison with regression detection
6. **CI/CD gating** — automated pass/fail based on score thresholds
