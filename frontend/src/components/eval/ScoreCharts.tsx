import type { EvalRun } from "../../types/eval";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from "recharts";

interface ScoreChartsProps {
  runs: EvalRun[];
}

export function ScoreCharts({ runs }: ScoreChartsProps) {
  const completedRuns = runs.filter((r) => r.status === "completed" && r.avg_score != null);

  if (completedRuns.length === 0) {
    return (
      <div className="text-center py-8 text-[var(--text-secondary)] text-sm">
        No completed runs with scores to display
      </div>
    );
  }

  const chartData = completedRuns.map((r) => ({
    name: r.name.length > 20 ? r.name.slice(0, 20) + "..." : r.name,
    score: Number(((r.avg_score ?? 0) * 100).toFixed(1)),
    latency: r.avg_latency_ms ?? 0,
    cost: (r.total_cost ?? 0) * 1000, // show in milli-dollars
  }));

  return (
    <div className="space-y-6">
      <div className="bg-[var(--bg-secondary)] rounded-xl p-4 border border-[var(--border)]">
        <h3 className="text-sm font-medium mb-4">Score by Run (%)</h3>
        <ResponsiveContainer width="100%" height={250}>
          <BarChart data={chartData}>
            <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
            <XAxis dataKey="name" tick={{ fill: "var(--text-secondary)", fontSize: 11 }} />
            <YAxis domain={[0, 100]} tick={{ fill: "var(--text-secondary)", fontSize: 11 }} />
            <Tooltip
              contentStyle={{
                backgroundColor: "var(--bg-primary)",
                border: "1px solid var(--border)",
                borderRadius: "8px",
                color: "var(--text-primary)",
              }}
            />
            <Bar dataKey="score" fill="var(--accent)" radius={[4, 4, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>

      <div className="bg-[var(--bg-secondary)] rounded-xl p-4 border border-[var(--border)]">
        <h3 className="text-sm font-medium mb-4">Latency by Run (ms)</h3>
        <ResponsiveContainer width="100%" height={250}>
          <BarChart data={chartData}>
            <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
            <XAxis dataKey="name" tick={{ fill: "var(--text-secondary)", fontSize: 11 }} />
            <YAxis tick={{ fill: "var(--text-secondary)", fontSize: 11 }} />
            <Tooltip
              contentStyle={{
                backgroundColor: "var(--bg-primary)",
                border: "1px solid var(--border)",
                borderRadius: "8px",
                color: "var(--text-primary)",
              }}
            />
            <Bar dataKey="latency" fill="var(--warning)" radius={[4, 4, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
