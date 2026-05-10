export interface EvalDataset {
  id: string;
  name: string;
  description: string;
  item_count: number;
  created_at: string;
  updated_at: string;
}

export interface EvalDatasetItem {
  id: string;
  dataset_id: string;
  input: string;
  expected_output?: string;
  metadata?: Record<string, unknown>;
  source_trace_id?: string;
  tags?: string[];
}

export interface EvalRun {
  id: string;
  name: string;
  dataset_id: string;
  dataset_name?: string;
  agent_id: string;
  model_config: {
    provider: string;
    model: string;
    temperature?: number;
  };
  prompt_version?: string;
  code_version?: string;
  status: "pending" | "running" | "completed" | "failed";
  total_items: number;
  completed_items: number;
  avg_score?: number;
  avg_latency_ms?: number;
  total_cost?: number;
  langfuse_experiment_id?: string;
  created_at: string;
  completed_at?: string;
}

export interface EvalRunItem {
  id: string;
  run_id: string;
  dataset_item_id: string;
  input: string;
  expected_output?: string;
  actual_output: string;
  trace_id?: string;
  scores: Record<string, number>;
  latency_ms: number;
  cost?: number;
  tokens_used?: number;
}

export interface EvalComparison {
  dataset_item_id: string;
  input: string;
  expected_output?: string;
  runs: {
    run_id: string;
    run_name: string;
    output: string;
    scores: Record<string, number>;
    latency_ms: number;
    cost?: number;
  }[];
}

export interface EvalComparisonSummary {
  run_id: string;
  run_name: string;
  model: string;
  prompt_version?: string;
  avg_scores: Record<string, number>;
  avg_latency_ms: number;
  total_cost: number;
  item_count: number;
}

export interface RerunRequest {
  trace_ids: string[];
  agent_id: string;
  model_config: {
    provider: string;
    model: string;
    temperature?: number;
  };
  prompt_version?: string;
  run_name: string;
}
