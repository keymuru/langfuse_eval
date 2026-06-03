import { useState, useCallback, useRef, useEffect } from "react";
import type { Message, ModelConfig, StreamChunk, ToolCall } from "../types/chat";
import { streamChat } from "../services/api";

export function useChat(conversationId: string | null, agentId: string, modelConfig: ModelConfig) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [isStreaming, setIsStreaming] = useState(false);
  const [currentToolCalls, setCurrentToolCalls] = useState<ToolCall[]>([]);
  const eventSourceRef = useRef<EventSource | null>(null);

  const sendMessage = useCallback(
    async (content: string, overrideConversationId?: string) => {
      const targetConversationId = overrideConversationId || conversationId;
      if (!targetConversationId || !content.trim() || isStreaming) return;

      const userMsg: Message = {
        id: crypto.randomUUID(),
        role: "user",
        content: content.trim(),
        timestamp: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, userMsg]);
      setIsStreaming(true);

      const assistantMsg: Message = {
        id: crypto.randomUUID(),
        role: "assistant",
        content: "",
        agent_id: agentId,
        model: modelConfig.model,
        provider: modelConfig.provider,
        tool_calls: [],
        timestamp: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, assistantMsg]);

      const es = streamChat(content, targetConversationId, agentId, modelConfig);
      eventSourceRef.current = es;

      es.onmessage = (event) => {
        try {
          const chunk: StreamChunk = JSON.parse(event.data);

          switch (chunk.type) {
            case "text_delta":
              setMessages((prev) => {
                const updated = [...prev];
                const last = updated[updated.length - 1];
                if (last.role === "assistant") {
                  last.content += chunk.content ?? "";
                }
                return updated;
              });
              break;

            case "tool_call":
              if (chunk.tool_call) {
                setCurrentToolCalls((prev) => [...prev, chunk.tool_call!]);
                setMessages((prev) => {
                  const updated = [...prev];
                  const last = updated[updated.length - 1];
                  if (last.role === "assistant" && last.tool_calls) {
                    last.tool_calls = [...last.tool_calls, chunk.tool_call!];
                  }
                  return updated;
                });
              }
              break;

            case "tool_result":
              if (chunk.tool_call) {
                setCurrentToolCalls((prev) =>
                  prev.map((tc) =>
                    tc.id === chunk.tool_call!.id ? { ...tc, ...chunk.tool_call!, status: "completed" } : tc
                  )
                );
              }
              break;

            case "metadata":
              setMessages((prev) => {
                const updated = [...prev];
                const last = updated[updated.length - 1];
                if (last.role === "assistant" && chunk.metadata) {
                  last.trace_id = chunk.metadata.trace_id as string;
                  last.tokens_used = chunk.metadata.tokens_used as number;
                  last.latency_ms = chunk.metadata.latency_ms as number;
                }
                return updated;
              });
              break;

            case "done":
              es.close();
              setIsStreaming(false);
              setCurrentToolCalls([]);
              break;

            case "error":
              es.close();
              setIsStreaming(false);
              setMessages((prev) => {
                const updated = [...prev];
                const last = updated[updated.length - 1];
                if (last.role === "assistant") {
                  last.content = `Error: ${chunk.error}`;
                }
                return updated;
              });
              break;
          }
        } catch {
          // ignore parse errors
        }
      };

      es.onerror = () => {
        es.close();
        setIsStreaming(false);
      };
    },
    [conversationId, agentId, modelConfig, isStreaming]
  );

  const stopStreaming = useCallback(() => {
    eventSourceRef.current?.close();
    setIsStreaming(false);
  }, []);

  useEffect(() => {
    return () => {
      eventSourceRef.current?.close();
    };
  }, []);

  return { messages, setMessages, isStreaming, currentToolCalls, sendMessage, stopStreaming };
}
