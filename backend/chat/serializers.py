from rest_framework import serializers
from .models import Conversation, Message, ToolCall


class ToolCallSerializer(serializers.ModelSerializer):
    class Meta:
        model = ToolCall
        fields = ["id", "name", "arguments", "result", "status", "created_at"]


class MessageSerializer(serializers.ModelSerializer):
    tool_calls = ToolCallSerializer(many=True, read_only=True)

    class Meta:
        model = Message
        fields = [
            "id", "role", "content", "agent_id", "model_name", "provider",
            "trace_id", "tokens_used", "latency_ms", "tool_calls", "created_at",
        ]


class ConversationSerializer(serializers.ModelSerializer):
    message_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Conversation
        fields = [
            "id", "title", "agent_id", "provider", "model",
            "created_at", "updated_at", "message_count",
        ]
