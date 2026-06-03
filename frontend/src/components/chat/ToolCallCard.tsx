import {
  ChevronDown,
  ChevronUp,
  Wrench,
  CheckCircle,
  AlertCircle,
  Loader2,
} from "lucide-react";
import { useState } from "react";
import type { ToolCall } from "../../types/chat";

interface ToolCallCardProps {
  toolCall: ToolCall;
}

export function ToolCallCard({ toolCall }: ToolCallCardProps) {
  const [expanded, setExpanded] = useState(false);

  const statusConfig = {
    pending: {
      icon: <Loader2 size={12} className="animate-spin text-[var(--text-secondary)]" />,
      label: "Pending",
      color: "text-[var(--text-secondary)]",
    },
    running: {
      icon: <Loader2 size={12} className="animate-spin text-[var(--accent)]" />,
      label: "Running",
      color: "text-[var(--accent)]",
    },
    completed: {
      icon: <CheckCircle size={12} className="text-[var(--success)]" />,
      label: "Done",
      color: "text-[var(--success)]",
    },
    error: {
      icon: <AlertCircle size={12} className="text-[var(--error)]" />,
      label: "Error",
      color: "text-[var(--error)]",
    },
  }[toolCall.status];

  return (
    <div className="rounded-[var(--radius-md)] border border-[var(--border)] overflow-hidden text-xs animate-fade-in">
      <button
        onClick={() => setExpanded(!expanded)}
        className="w-full flex items-center gap-2.5 px-3.5 py-2.5 hover:bg-[var(--bg-hover)] transition-colors duration-150"
      >
        <Wrench size={13} className="text-[var(--accent)]" />
        <span className="font-medium text-[var(--text-primary)]" style={{ fontFamily: "var(--font-mono)" }}>{toolCall.name}</span>
        <span className={`flex items-center gap-1 ${statusConfig.color}`}>
          {statusConfig.icon}
          <span className="text-[10px]">{statusConfig.label}</span>
        </span>
        <span className="ml-auto text-[var(--text-tertiary)]">
          {expanded ? <ChevronUp size={13} /> : <ChevronDown size={13} />}
        </span>
      </button>

      {expanded && (
        <div className="px-3.5 pb-3 space-y-2 border-t border-[var(--border)] pt-2.5 animate-fade-in">
          <div>
            <span className="text-[0.7rem] uppercase tracking-[0.06em] text-[var(--text-tertiary)] font-semibold">
              Arguments
            </span>
            <pre className="mt-1 bg-[var(--bg-secondary)] rounded-[var(--radius-sm)] p-3 overflow-x-auto text-[var(--text-secondary)] border border-[var(--border)]" style={{ fontFamily: "var(--font-mono)", fontSize: "0.82rem" }}>
              {JSON.stringify(toolCall.arguments, null, 2)}
            </pre>
          </div>
          {toolCall.result && (
            <div>
              <span className="text-[0.7rem] uppercase tracking-[0.06em] text-[var(--text-tertiary)] font-semibold">
                Result
              </span>
              <pre className="mt-1 bg-[var(--bg-secondary)] rounded-[var(--radius-sm)] p-3 overflow-x-auto max-h-40 text-[var(--text-secondary)] border border-[var(--border)]" style={{ fontFamily: "var(--font-mono)", fontSize: "0.82rem" }}>
                {toolCall.result}
              </pre>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
