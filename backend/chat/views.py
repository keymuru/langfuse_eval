import json
import time
import logging
import asyncio

from django.http import StreamingHttpResponse, JsonResponse
from rest_framework import viewsets, status
from rest_framework.decorators import api_view, action
from rest_framework.response import Response
from asgiref.sync import sync_to_async

from .models import Conversation, Message, ToolCall
from .serializers import ConversationSerializer, MessageSerializer
from .copilot_service import create_chat_session, stream_session_response, shutdown_client
from agents.registry import get_agent
from tracing.langfuse_client import get_langfuse, flush_langfuse

logger = logging.getLogger(__name__)


class ConversationViewSet(viewsets.ModelViewSet):
    queryset = Conversation.objects.all()
    serializer_class = ConversationSerializer

    def create(self, request, *args, **kwargs):
        agent_id = request.data.get("agent_id", "general_chat")
        model_config = request.data.get("model_config", {})
        conv = Conversation.objects.create(
            agent_id=agent_id,
            provider=model_config.get("provider", "openai"),
            model=model_config.get("model", "gpt-4o"),
        )
        return Response(ConversationSerializer(conv).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get"])
    def messages(self, request, pk=None):
        conv = self.get_object()
        messages = conv.messages.all()
        return Response(MessageSerializer(messages, many=True).data)


@api_view(["GET"])
def list_agents(request):
    """List all available agents."""
    from agents.registry import get_all_agents

    agents = get_all_agents()
    return Response(agents)


async def stream_chat(request):
    """
    Async SSE streaming chat endpoint using GitHub Copilot SDK.
    Query params: message, conversation_id, agent_id, provider, model, temperature
    """
    message = request.GET.get("message", "")
    conversation_id = request.GET.get("conversation_id")
    agent_id = request.GET.get("agent_id", "general_chat")
    model_name = request.GET.get("model", "gpt-4o")

    if not message or not conversation_id:
        return JsonResponse({"error": "message and conversation_id required"}, status=400)

    try:
        conversation = await sync_to_async(Conversation.objects.get)(id=conversation_id)
    except Conversation.DoesNotExist:
        return JsonResponse({"error": "Conversation not found"}, status=404)

    # Save user message
    await sync_to_async(Message.objects.create)(
        conversation=conversation, role="user", content=message
    )

    # Get agent system prompt
    agent = get_agent(agent_id)
    system_prompt = (
        agent.get("system_prompt", "You are a helpful AI assistant.")
        if agent
        else "You are a helpful AI assistant."
    )

    async def event_stream():
        langfuse = get_langfuse()
        trace = None
        generation = None
        start_time = time.time()
        full_response = ""

        # Create Langfuse trace (root observation)
        if langfuse:
            try:
                trace = langfuse.start_observation(
                    name=f"chat-{agent_id}",
                    as_type="span",
                    input=message,
                    metadata={
                        "agent_id": agent_id,
                        "model": model_name,
                        "conversation_id": str(conversation_id),
                    },
                )
            except Exception as e:
                logger.warning("Failed to create Langfuse trace: %s", e)

        session = None
        try:
            # Create Copilot session (with nested span)
            session_span = None
            if trace:
                session_span = trace.start_observation(name="create_session", as_type="span", input={"model": model_name, "agent": agent_id})

            session = await create_chat_session(
                model=model_name,
                system_prompt=system_prompt,
                agent_id=agent_id,
            )

            if session_span:
                session_span.update(output={"status": "created"})
                session_span.end()

            # Create generation for streaming response
            if trace:
                generation = trace.start_observation(
                    name="copilot_stream",
                    as_type="generation",
                    model=model_name,
                    input=message,
                    metadata={"agent_id": agent_id},
                )

            # Stream response
            async for event in stream_session_response(session, message):
                if event["type"] == "text_delta":
                    full_response += event.get("content", "")
                    data = json.dumps({"type": "text_delta", "content": event["content"]})
                    yield f"data: {data}\n\n"

                elif event["type"] == "tool_call":
                    # Log tool call as nested span
                    if trace:
                        tool_span = trace.start_observation(
                            name=f"tool:{event.get('tool_name', 'unknown')}",
                            as_type="span",
                            input={"tool_name": event.get("tool_name")},
                        )
                        tool_span.end()

                    data = json.dumps({
                        "type": "tool_call",
                        "tool_name": event.get("tool_name", ""),
                    })
                    yield f"data: {data}\n\n"

                elif event["type"] == "error":
                    if generation:
                        generation.update(output=full_response, level="ERROR", status_message=event["error"])
                        generation.end()
                    data = json.dumps({"type": "error", "error": event["error"]})
                    yield f"data: {data}\n\n"
                    return

                elif event["type"] == "done":
                    full_response = event.get("full_response", full_response)
                    break

            # End generation successfully
            if generation:
                generation.update(output=full_response)
                generation.end()

        except Exception as e:
            logger.exception("Copilot session error")
            data = json.dumps({"type": "error", "error": str(e)})
            yield f"data: {data}\n\n"
            return
        finally:
            if session:
                try:
                    await session.destroy()
                except Exception:
                    pass

        # Calculate metrics
        latency_ms = (time.time() - start_time) * 1000

        # Save assistant message
        assistant_msg = await sync_to_async(Message.objects.create)(
            conversation=conversation,
            role="assistant",
            content=full_response,
            agent_id=agent_id,
            model_name=model_name,
            provider="copilot-sdk",
            trace_id=trace.trace_id if trace else "",
            latency_ms=latency_ms,
        )

        # Update conversation title
        msg_count = await sync_to_async(
            conversation.messages.filter(role="user").count
        )()
        if msg_count == 1:
            conversation.title = message[:50]
            await sync_to_async(conversation.save)(update_fields=["title"])

        # Send metadata
        meta = {
            "type": "metadata",
            "metadata": {
                "trace_id": trace.trace_id if trace else "",
                "latency_ms": round(latency_ms, 1),
                "message_id": str(assistant_msg.id),
            },
        }
        yield f"data: {json.dumps(meta)}\n\n"

        # End and flush Langfuse trace
        if trace:
            try:
                trace.update(output=full_response[:500])
                trace.end()
            except Exception:
                pass
        flush_langfuse()

        yield f"data: {json.dumps({'type': 'done'})}\n\n"

    response = StreamingHttpResponse(event_stream(), content_type="text/event-stream")
    response["Cache-Control"] = "no-cache"
    response["X-Accel-Buffering"] = "no"
    return response
