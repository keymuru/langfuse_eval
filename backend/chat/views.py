import json
import time
import logging

from django.http import StreamingHttpResponse, JsonResponse
from rest_framework import viewsets, status
from rest_framework.decorators import api_view, action
from rest_framework.response import Response

from .models import Conversation, Message, ToolCall
from .serializers import ConversationSerializer, MessageSerializer
from .llm_providers import get_provider, ModelConfig, LLMStreamChunk
from .tools import execute_tool, get_tools_for_openai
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


@api_view(["GET"])
def stream_chat(request):
    """
    SSE streaming chat endpoint.
    Query params: message, conversation_id, agent_id, provider, model, temperature
    """
    message = request.GET.get("message", "")
    conversation_id = request.GET.get("conversation_id")
    agent_id = request.GET.get("agent_id", "general_chat")
    provider_name = request.GET.get("provider", "openai")
    model_name = request.GET.get("model", "gpt-4o")
    temperature = float(request.GET.get("temperature", "0.7"))

    if not message or not conversation_id:
        return JsonResponse({"error": "message and conversation_id required"}, status=400)

    try:
        conversation = Conversation.objects.get(id=conversation_id)
    except Conversation.DoesNotExist:
        return JsonResponse({"error": "Conversation not found"}, status=404)

    # Save user message
    user_msg = Message.objects.create(
        conversation=conversation, role="user", content=message
    )

    # Build message history
    history = list(
        conversation.messages.values_list("role", "content").order_by("created_at")
    )
    chat_messages = []

    # Get agent and system prompt
    agent = get_agent(agent_id)
    system_prompt = agent.get("system_prompt", "You are a helpful AI assistant.") if agent else "You are a helpful AI assistant."
    chat_messages.append({"role": "system", "content": system_prompt})

    for role, content in history:
        if role in ("user", "assistant"):
            chat_messages.append({"role": role, "content": content})

    config = ModelConfig(
        provider=provider_name,
        model=model_name,
        temperature=temperature,
        system_prompt=system_prompt,
    )

    def event_stream():
        langfuse = get_langfuse()
        trace = None
        generation = None
        start_time = time.time()
        full_response = ""

        # Create Langfuse trace
        if langfuse:
            try:
                trace = langfuse.trace(
                    name=f"chat-{agent_id}",
                    input=message,
                    metadata={
                        "agent_id": agent_id,
                        "provider": provider_name,
                        "model": model_name,
                        "conversation_id": str(conversation_id),
                    },
                    session_id=str(conversation_id),
                )
                generation = trace.generation(
                    name="llm-response",
                    model=model_name,
                    input=chat_messages,
                    metadata={"provider": provider_name, "temperature": temperature},
                )
            except Exception as e:
                logger.warning("Failed to create Langfuse trace: %s", e)

        try:
            provider = get_provider(provider_name)

            for chunk in provider.stream(chat_messages, config):
                if chunk.content:
                    full_response += chunk.content
                    data = json.dumps({"type": "text_delta", "content": chunk.content})
                    yield f"data: {data}\n\n"

                if chunk.is_done:
                    break

        except Exception as e:
            logger.exception("Streaming error")
            data = json.dumps({"type": "error", "error": str(e)})
            yield f"data: {data}\n\n"
            return

        # Calculate metrics
        latency_ms = (time.time() - start_time) * 1000

        # Save assistant message
        assistant_msg = Message.objects.create(
            conversation=conversation,
            role="assistant",
            content=full_response,
            agent_id=agent_id,
            model_name=model_name,
            provider=provider_name,
            trace_id=trace.id if trace else "",
            latency_ms=latency_ms,
        )

        # Update conversation title from first user message
        if conversation.messages.filter(role="user").count() == 1:
            conversation.title = message[:50]
            conversation.save(update_fields=["title"])

        # Send metadata
        meta = {
            "type": "metadata",
            "metadata": {
                "trace_id": trace.id if trace else "",
                "latency_ms": round(latency_ms, 1),
                "message_id": str(assistant_msg.id),
            },
        }
        yield f"data: {json.dumps(meta)}\n\n"

        # Finalize Langfuse
        if generation:
            try:
                generation.end(output=full_response)
            except Exception:
                pass
        if trace:
            try:
                trace.update(output=full_response[:500])
            except Exception:
                pass

        flush_langfuse()

        # Done
        yield f"data: {json.dumps({'type': 'done'})}\n\n"

    response = StreamingHttpResponse(event_stream(), content_type="text/event-stream")
    response["Cache-Control"] = "no-cache"
    response["X-Accel-Buffering"] = "no"
    return response
