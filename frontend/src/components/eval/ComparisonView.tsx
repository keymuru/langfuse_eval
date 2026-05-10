import type { EvalComparison, EvalComparisonSummary } from "../../types/eval";

interface ComparisonViewProps {
  comparison: {
    items: EvalComparison[];
    summary: EvalComparisonSummary[];
  };
}

export function ComparisonView({ comparison }: ComparisonViewProps) {
  const { items, summary } = comparison;

  return (
    <div className="space-y-6">
      {/* Summary cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {summary.map((s) => (
          <div
            key={s.run_id}
            className="bg-[var(--bg-secondary)] rounded-xl p-4 border border-[var(--border)]"
          >
            <div className="font-medium text-sm">{s.run_name}</div>
            <div className="text-xs text-[var(--text-secondary)] mt-0.5">
              {s.model} {s.prompt_version && `• Prompt ${s.prompt_version}`}
            </div>
            <div className="grid grid-cols-3 gap-2 mt-3">
              {Object.entries(s.avg_scores).map(([key, value]) => (
                <div key={key} className="text-center">
                  <div className="text-lg font-bold">{(value * 100).toFixed(1)}%</div>
                  <div className="text-xs text-[var(--text-secondary)] capitalize">{key}</div>
                </div>
              ))}
              <div className="text-center">
                <div className="text-lg font-bold">{s.avg_latency_ms.toFixed(0)}ms</div>
                <div className="text-xs text-[var(--text-secondary)]">Latency</div>
              </div>
              <div className="text-center">
                <div className="text-lg font-bold">${s.total_cost.toFixed(4)}</div>
                <div className="text-xs text-[var(--text-secondary)]">Cost</div>
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Item-by-item comparison */}
      <div className="space-y-3">
        <h3 className="text-sm font-medium text-[var(--text-secondary)] uppercase tracking-wider">
          Item-by-Item Comparison
        </h3>
        {items.map((item, idx) => (
          <div
            key={item.dataset_item_id}
            className="bg-[var(--bg-secondary)] rounded-xl p-4 border border-[var(--border)]"
          >
            <div className="text-sm font-medium mb-2">
              #{idx + 1}: {item.input.slice(0, 100)}{item.input.length > 100 ? "..." : ""}
            </div>
            {item.expected_output && (
              <div className="text-xs text-[var(--text-secondary)] mb-3">
                <span className="font-medium">Expected:</span> {item.expected_output.slice(0, 200)}
              </div>
            )}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              {item.runs.map((run) => (
                <div
                  key={run.run_id}
                  className="bg-[var(--bg-primary)] rounded-lg p-3 border border-[var(--border)]"
                >
                  <div className="flex items-center justify-between mb-1">
                    <span className="text-xs font-medium text-[var(--accent)]">{run.run_name}</span>
                    <span className="text-xs text-[var(--text-secondary)]">{run.latency_ms}ms</span>
                  </div>
                  <div className="text-sm whitespace-pre-wrap mb-2">{run.output}</div>
                  <div className="flex gap-2">
                    {Object.entries(run.scores).map(([key, value]) => (
                      <span
                        key={key}
                        className={`text-xs px-2 py-0.5 rounded-full ${
                          value >= 0.8
                            ? "bg-green-500/10 text-[var(--success)]"
                            : value >= 0.5
                            ? "bg-yellow-500/10 text-[var(--warning)]"
                            : "bg-red-500/10 text-[var(--error)]"
                        }`}
                      >
                        {key}: {(value * 100).toFixed(0)}%
                      </span>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
