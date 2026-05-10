import { useState, useEffect, useCallback } from "react";
import type { Agent } from "../types/chat";
import { getAgents } from "../services/api";

export function useAgents() {
  const [agents, setAgents] = useState<Agent[]>([]);
  const [selectedAgent, setSelectedAgent] = useState<string>("general_chat");
  const [loading, setLoading] = useState(true);

  const fetchAgents = useCallback(async () => {
    try {
      setLoading(true);
      const data = await getAgents();
      setAgents(data);
      if (data.length > 0 && !data.find((a) => a.id === selectedAgent)) {
        setSelectedAgent(data[0].id);
      }
    } catch {
      // Fallback agents when backend is not available
      setAgents([
        { id: "general_chat", name: "General Chat", description: "General-purpose AI assistant", tools: [] },
        { id: "web_search", name: "Web Search", description: "Search the web for information", tools: ["web_search"] },
        { id: "code_execution", name: "Code Execution", description: "Execute Python code", tools: ["execute_python"] },
        { id: "rag", name: "RAG Agent", description: "Retrieve and answer from documents", tools: ["retrieve_documents"] },
      ]);
    } finally {
      setLoading(false);
    }
  }, [selectedAgent]);

  useEffect(() => {
    fetchAgents();
  }, []);

  return { agents, selectedAgent, setSelectedAgent, loading, refetch: fetchAgents };
}
