import { useState, useEffect, useCallback } from "react";
import type { Conversation, ModelConfig } from "../types/chat";
import { getConversations, createConversation } from "../services/api";

export function useConversations() {
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [activeConversation, setActiveConversation] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const fetchConversations = useCallback(async () => {
    try {
      setLoading(true);
      const data = await getConversations();
      setConversations(data);
    } catch {
      setConversations([]);
    } finally {
      setLoading(false);
    }
  }, []);

  const startNewConversation = useCallback(
    async (agentId: string, modelConfig: ModelConfig) => {
      try {
        const conv = await createConversation({ agent_id: agentId, model_config: modelConfig });
        setConversations((prev) => [conv, ...prev]);
        setActiveConversation(conv.id);
        return conv.id;
      } catch {
        // Fallback: use a local-only conversation ID
        const localId = crypto.randomUUID();
        const localConv: Conversation = {
          id: localId,
          title: "New Conversation",
          agent_id: agentId,
          model: modelConfig.model,
          provider: modelConfig.provider,
          created_at: new Date().toISOString(),
          updated_at: new Date().toISOString(),
          message_count: 0,
        };
        setConversations((prev) => [localConv, ...prev]);
        setActiveConversation(localId);
        return localId;
      }
    },
    []
  );

  useEffect(() => {
    fetchConversations();
  }, []);

  return {
    conversations,
    activeConversation,
    setActiveConversation,
    startNewConversation,
    loading,
    refetch: fetchConversations,
  };
}
