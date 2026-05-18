"""
GitHub Copilot SDK service layer.
Manages CopilotClient lifecycle and session creation.
"""

import asyncio
import logging
from typing import AsyncGenerator

from django.conf import settings
from langfuse import observe
from copilot import CopilotClient, ProviderConfig
from copilot.session import (
    CopilotSession,
    PermissionHandler,
    SessionEvent,
    SystemMessageReplaceConfig,
)
from copilot.generated.session_events import SessionEventType

from .copilot_tools import ALL_TOOLS

logger = logging.getLogger(__name__)

# Module-level client singleton
_client: CopilotClient | None = None
_client_lock = asyncio.Lock()


def _build_provider_config() -> ProviderConfig | None:
    """Build BYOK provider config from settings."""
    api_key = settings.COPILOT_BYOK_API_KEY or settings.OPENAI_API_KEY
    if not api_key:
        return None

    provider_type = settings.COPILOT_BYOK_PROVIDER or "openai"
    config: ProviderConfig = {"type": provider_type, "api_key": api_key}

    if settings.COPILOT_BYOK_BASE_URL:
        config["base_url"] = settings.COPILOT_BYOK_BASE_URL

    return config


async def get_client() -> CopilotClient:
    """Get or create the singleton CopilotClient."""
    global _client
    async with _client_lock:
        if _client is None:
            _client = CopilotClient()
            await _client.__aenter__()
            logger.info("CopilotClient started")
        return _client


async def shutdown_client():
    """Shutdown the CopilotClient (call on app shutdown)."""
    global _client
    async with _client_lock:
        if _client is not None:
            await _client.__aexit__(None, None, None)
            _client = None
            logger.info("CopilotClient stopped")


def get_system_prompt(agent_id: str, fallback: str) -> str:
    """
    Fetch system prompt from Langfuse prompt management.
    Falls back to provided default if not found.
    """
    try:
        from tracing.langfuse_client import get_langfuse

        langfuse = get_langfuse()
        if langfuse:
            prompt = langfuse.get_prompt(agent_id)
            compiled = prompt.compile()
            logger.info("Using Langfuse prompt for agent '%s' (v%s)", agent_id, prompt.version)
            return compiled
    except Exception as e:
        logger.debug("Langfuse prompt not found for '%s', using fallback: %s", agent_id, e)
    return fallback


@observe(name="create_chat_session", as_type="span")
async def create_chat_session(
    model: str | None = None,
    system_prompt: str | None = None,
    agent_id: str = "general_chat",
    github_token: str | None = None,
) -> CopilotSession:
    """Create a new Copilot session configured for chat."""
    client = await get_client()

    # Try Langfuse prompt management
    final_prompt = get_system_prompt(agent_id, system_prompt or "You are a helpful AI assistant.")

    kwargs = {
        "on_permission_request": PermissionHandler.approve_all,
        "model": model or settings.COPILOT_DEFAULT_MODEL,
        "streaming": True,
        "tools": ALL_TOOLS,
    }

    # Auth: prefer GitHub token, fall back to BYOK
    token = github_token or settings.COPILOT_GITHUB_TOKEN
    if token:
        kwargs["github_token"] = token
    else:
        provider_config = _build_provider_config()
        if provider_config:
            kwargs["provider"] = provider_config

    # System prompt
    kwargs["system_message"] = SystemMessageReplaceConfig(
        mode="replace", content=final_prompt
    )

    session = await client.create_session(**kwargs)
    return session


@observe(name="copilot_stream", as_type="generation")
async def stream_session_response(
    session: CopilotSession,
    message: str,
) -> AsyncGenerator[dict, None]:
    """
    Send a message to a Copilot session and yield streaming events as dicts.
    Event format: {"type": "text_delta"|"tool_call"|"done"|"error", ...}
    """
    event_queue: asyncio.Queue[SessionEvent | None] = asyncio.Queue()

    def on_event(event: SessionEvent):
        event_queue.put_nowait(event)

    unsubscribe = session.on(on_event)

    try:
        await session.send(message)

        full_response = ""
        while True:
            try:
                event = await asyncio.wait_for(event_queue.get(), timeout=120.0)
            except asyncio.TimeoutError:
                yield {"type": "error", "error": "Session timeout"}
                break

            if event is None:
                break

            if event.type == SessionEventType.ASSISTANT_MESSAGE_DELTA:
                content = event.data.content if hasattr(event.data, "content") else ""
                if content:
                    full_response += content
                    yield {"type": "text_delta", "content": content}

            elif event.type == SessionEventType.ASSISTANT_MESSAGE:
                content = event.data.content if hasattr(event.data, "content") else ""
                if content and not full_response:
                    full_response = content
                    yield {"type": "text_delta", "content": content}

                tool_requests = getattr(event.data, "tool_requests", None)
                if tool_requests:
                    for tr in tool_requests:
                        yield {
                            "type": "tool_call",
                            "tool_name": getattr(tr, "name", "unknown"),
                            "tool_call_id": getattr(tr, "id", ""),
                        }

            elif event.type == SessionEventType.TOOL_EXECUTION_COMPLETE:
                yield {"type": "tool_result", "data": str(event.data)}

            elif event.type == SessionEventType.SESSION_IDLE:
                yield {"type": "done", "full_response": full_response}
                break

            elif event.type == SessionEventType.SESSION_ERROR:
                error_msg = str(event.data) if event.data else "Unknown error"
                yield {"type": "error", "error": error_msg}
                break

    except Exception as e:
        logger.exception("Error in stream_session_response")
        yield {"type": "error", "error": str(e)}
    finally:
        unsubscribe()
