export interface Message {
  id: string;
  role: "user" | "assistant" | "system" | "tool";
  content: string;
  agent_id?: string;
  model?: string;
  provider?: string;
  tool_calls?: ToolCall[];
  trace_id?: string;
  timestamp: string;
  tokens_used?: number;
  latency_ms?: number;
}

export interface ToolCall {
  id: string;
  name: string;
  arguments: Record<string, unknown>;
  result?: string;
  status: "pending" | "running" | "completed" | "error";
}

export interface Conversation {
  id: string;
  title: string;
  agent_id: string;
  model: string;
  provider: string;
  created_at: string;
  updated_at: string;
  message_count: number;
}

export interface Agent {
  id: string;
  name: string;
  description: string;
  tools: string[];
}

export interface ModelConfig {
  provider: string;
  model: string;
  temperature?: number;
  max_tokens?: number;
}

export interface ChatRequest {
  message: string;
  conversation_id?: string;
  agent_id: string;
  model_config: ModelConfig;
}

export interface StreamChunk {
  type: "text_delta" | "tool_call" | "tool_result" | "metadata" | "done" | "error";
  content?: string;
  tool_call?: ToolCall;
  metadata?: Record<string, unknown>;
  error?: string;
}
