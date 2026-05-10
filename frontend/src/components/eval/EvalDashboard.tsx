import { useEffect, useState } from "react";
import {
  BarChart3,
  Play,
  RefreshCw,
  GitCompare,
  Database,
  Plus,
  Upload,
  ChevronRight,
  CheckCircle,
  Clock,
  AlertCircle,
  Loader2,
} from "lucide-react";
import { useEval } from "../../hooks/useEval";
import type { EvalRun } from "../../types/eval";
import type { ModelConfig } from "../../types/chat";
import { ScoreCharts } from "./ScoreCharts";
import { ComparisonView } from "./ComparisonView";

export function EvalDashboard() {
  const {
    datasets,
    runs,
    comparison,
    loading,
    fetchDatasets,
    fetchRuns,
    doCompare,
    launchRun,
  } = useEval();

  const [activeTab, setActiveTab] = useState<"datasets" | "runs" | "compare">("runs");
  const [selectedRunIds, setSelectedRunIds] = useState<string[]>([]);
  const [showNewRun, setShowNewRun] = useState(false);

  useEffect(() => {
    fetchDatasets();
    fetchRuns();
  }, []);

  const handleCompare = () => {
    if (selectedRunIds.length >= 2) {
      doCompare(selectedRunIds);
      setActiveTab("compare");
    }
  };

  const toggleRunSelection = (runId: string) => {
    setSelectedRunIds((prev) =>
      prev.includes(runId) ? prev.filter((id) => id !== runId) : [...prev, runId]
    );
  };

  const statusBadge = (status: EvalRun["status"]) => {
    const configs = {
      pending: { icon: <Clock size={12} />, color: "text-[var(--text-secondary)]", bg: "bg-[var(--bg-tertiary)]" },
      running: { icon: <Loader2 size={12} className="animate-spin" />, color: "text-[var(--accent)]", bg: "bg-blue-500/10" },
      completed: { icon: <CheckCircle size={12} />, color: "text-[var(--success)]", bg: "bg-green-500/10" },
      failed: { icon: <AlertCircle size={12} />, color: "text-[var(--error)]", bg: "bg-red-500/10" },
    };
    const config = configs[status];
    return (
      <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs ${config.color} ${config.bg}`}>
        {config.icon} {status}
      </span>
    );
  };

  return (
    <div className="flex flex-col h-full">
      {/* Header */}
      <div className="flex items-center justify-between px-6 py-3 border-b border-[var(--border)]">
        <div className="flex items-center gap-2">
          <BarChart3 size={20} className="text-[var(--accent)]" />
          <span className="font-medium">Evaluation Dashboard</span>
        </div>
        <div className="flex items-center gap-2">
          {selectedRunIds.length >= 2 && (
            <button
              onClick={handleCompare}
              className="flex items-center gap-1.5 px-3 py-1.5 text-sm bg-[var(--accent)] text-white rounded-lg hover:bg-[var(--accent-hover)] transition"
            >
              <GitCompare size={14} /> Compare ({selectedRunIds.length})
            </button>
          )}
          <button
            onClick={() => setShowNewRun(!showNewRun)}
            className="flex items-center gap-1.5 px-3 py-1.5 text-sm bg-[var(--success)] text-white rounded-lg hover:opacity-90 transition"
          >
            <Play size={14} /> New Run
          </button>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex border-b border-[var(--border)]">
        {(["runs", "datasets", "compare"] as const).map((tab) => (
          <button
            key={tab}
            onClick={() => setActiveTab(tab)}
            className={`px-6 py-2.5 text-sm font-medium transition border-b-2 ${
              activeTab === tab
                ? "border-[var(--accent)] text-[var(--accent)]"
                : "border-transparent text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
            }`}
          >
            {tab === "runs" && "Eval Runs"}
            {tab === "datasets" && "Datasets"}
            {tab === "compare" && "Comparison"}
          </button>
        ))}
      </div>

      {/* Content */}
      <div className="flex-1 overflow-y-auto p-6">
        {activeTab === "runs" && (
          <div className="space-y-3">
            {runs.length === 0 && !loading && (
              <div className="text-center py-12 text-[var(--text-secondary)]">
                <BarChart3 size={48} className="mx-auto mb-4 opacity-30" />
                <p>No evaluation runs yet</p>
                <p className="text-sm mt-1">Create a dataset and launch your first eval run</p>
              </div>
            )}
            {runs.map((run) => (
              <div
                key={run.id}
                className={`bg-[var(--bg-secondary)] rounded-xl p-4 border transition cursor-pointer ${
                  selectedRunIds.includes(run.id)
                    ? "border-[var(--accent)]"
                    : "border-[var(--border)] hover:border-[var(--text-secondary)]"
                }`}
                onClick={() => toggleRunSelection(run.id)}
              >
                <div className="flex items-center justify-between">
                  <div>
                    <div className="flex items-center gap-2">
                      <input
                        type="checkbox"
                        checked={selectedRunIds.includes(run.id)}
                        onChange={() => toggleRunSelection(run.id)}
                        className="rounded"
                        onClick={(e) => e.stopPropagation()}
                      />
                      <span className="font-medium">{run.name}</span>
                      {statusBadge(run.status)}
                    </div>
                    <div className="flex items-center gap-4 mt-1 text-xs text-[var(--text-secondary)]">
                      <span>Dataset: {run.dataset_name ?? run.dataset_id}</span>
                      <span>Model: {run.model_config.model}</span>
                      {run.prompt_version && <span>Prompt: {run.prompt_version}</span>}
                      <span>{new Date(run.created_at).toLocaleDateString()}</span>
                    </div>
                  </div>
                  <div className="flex items-center gap-6 text-sm">
                    {run.avg_score != null && (
                      <div className="text-center">
                        <div className="text-lg font-bold">{(run.avg_score * 100).toFixed(1)}%</div>
                        <div className="text-xs text-[var(--text-secondary)]">Score</div>
                      </div>
                    )}
                    {run.avg_latency_ms != null && (
                      <div className="text-center">
                        <div className="text-lg font-bold">{run.avg_latency_ms.toFixed(0)}ms</div>
                        <div className="text-xs text-[var(--text-secondary)]">Latency</div>
                      </div>
                    )}
                    <div className="text-center">
                      <div className="text-lg font-bold">
                        {run.completed_items}/{run.total_items}
                      </div>
                      <div className="text-xs text-[var(--text-secondary)]">Items</div>
                    </div>
                    <ChevronRight size={16} className="text-[var(--text-secondary)]" />
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}

        {activeTab === "datasets" && (
          <div className="space-y-3">
            {datasets.length === 0 && !loading && (
              <div className="text-center py-12 text-[var(--text-secondary)]">
                <Database size={48} className="mx-auto mb-4 opacity-30" />
                <p>No datasets yet</p>
                <p className="text-sm mt-1">Create a dataset to get started with evaluations</p>
              </div>
            )}
            {datasets.map((ds) => (
              <div
                key={ds.id}
                className="bg-[var(--bg-secondary)] rounded-xl p-4 border border-[var(--border)]"
              >
                <div className="flex items-center justify-between">
                  <div>
                    <div className="font-medium">{ds.name}</div>
                    <div className="text-sm text-[var(--text-secondary)] mt-0.5">
                      {ds.description}
                    </div>
                  </div>
                  <div className="flex items-center gap-4">
                    <div className="text-center">
                      <div className="text-lg font-bold">{ds.item_count}</div>
                      <div className="text-xs text-[var(--text-secondary)]">Items</div>
                    </div>
                    <button className="p-2 rounded-lg hover:bg-[var(--bg-tertiary)] text-[var(--text-secondary)] transition">
                      <Upload size={16} />
                    </button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}

        {activeTab === "compare" && comparison && (
          <ComparisonView comparison={comparison} />
        )}

        {activeTab === "compare" && !comparison && (
          <div className="text-center py-12 text-[var(--text-secondary)]">
            <GitCompare size={48} className="mx-auto mb-4 opacity-30" />
            <p>Select 2 or more eval runs to compare</p>
            <p className="text-sm mt-1">Go to Eval Runs tab and check the runs to compare</p>
          </div>
        )}
      </div>
    </div>
  );
}
