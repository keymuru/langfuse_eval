import axios from "axios";
import type { Conversation, Agent, ModelConfig } from "../types/chat";
import type {
  EvalDataset,
  EvalDatasetItem,
  EvalRun,
  EvalRunItem,
  EvalComparison,
  EvalComparisonSummary,
  RerunRequest,
} from "../types/eval";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "";

const api = axios.create({
  baseURL: `${API_BASE}/api`,
  headers: { "Content-Type": "application/json" },
});

// ── Chat APIs ──────────────────────────────────────────────
export const getAgents = () => api.get<Agent[]>("/chat/agents/").then((r) => r.data);

export const getConversations = () =>
  api.get<Conversation[]>("/chat/conversations/").then((r) => r.data);

export const getConversation = (id: string) =>
  api.get(`/chat/conversations/${id}/`).then((r) => r.data);

export const createConversation = (data: { agent_id: string; model_config: ModelConfig }) =>
  api.post<Conversation>("/chat/conversations/", data).then((r) => r.data);

export const getMessages = (conversationId: string) =>
  api.get(`/chat/conversations/${conversationId}/messages/`).then((r) => r.data);

// SSE streaming — returns an EventSource
export const streamChat = (
  message: string,
  conversationId: string,
  agentId: string,
  modelConfig: ModelConfig
): EventSource => {
  const params = new URLSearchParams({
    message,
    conversation_id: conversationId,
    agent_id: agentId,
    provider: modelConfig.provider,
    model: modelConfig.model,
    temperature: String(modelConfig.temperature ?? 0.7),
  });
  return new EventSource(`${API_BASE}/api/chat/stream/?${params}`);
};

// ── Eval APIs ──────────────────────────────────────────────
export const getDatasets = () =>
  api.get<EvalDataset[]>("/eval/datasets/").then((r) => r.data);

export const getDataset = (id: string) =>
  api.get<EvalDataset>(`/eval/datasets/${id}/`).then((r) => r.data);

export const createDataset = (data: { name: string; description: string }) =>
  api.post<EvalDataset>("/eval/datasets/", data).then((r) => r.data);

export const getDatasetItems = (datasetId: string) =>
  api.get<EvalDatasetItem[]>(`/eval/datasets/${datasetId}/items/`).then((r) => r.data);

export const createDatasetItem = (datasetId: string, data: Partial<EvalDatasetItem>) =>
  api.post<EvalDatasetItem>(`/eval/datasets/${datasetId}/items/`, data).then((r) => r.data);

export const uploadDatasetItems = (datasetId: string, file: File) => {
  const formData = new FormData();
  formData.append("file", file);
  return api
    .post(`/eval/datasets/${datasetId}/upload/`, formData, {
      headers: { "Content-Type": "multipart/form-data" },
    })
    .then((r) => r.data);
};

// Eval runs
export const getEvalRuns = () =>
  api.get<EvalRun[]>("/eval/runs/").then((r) => r.data);

export const getEvalRun = (id: string) =>
  api.get<EvalRun>(`/eval/runs/${id}/`).then((r) => r.data);

export const createEvalRun = (data: {
  name: string;
  dataset_id: string;
  agent_id: string;
  model_config: ModelConfig;
  prompt_version?: string;
}) => api.post<EvalRun>("/eval/runs/", data).then((r) => r.data);

export const getEvalRunItems = (runId: string) =>
  api.get<EvalRunItem[]>(`/eval/runs/${runId}/items/`).then((r) => r.data);

// Comparison
export const compareRuns = (runIds: string[]) =>
  api
    .post<{ items: EvalComparison[]; summary: EvalComparisonSummary[] }>("/eval/compare/", {
      run_ids: runIds,
    })
    .then((r) => r.data);

// Re-run
export const rerunTraces = (data: RerunRequest) =>
  api.post<EvalRun>("/eval/rerun/", data).then((r) => r.data);

export default api;
