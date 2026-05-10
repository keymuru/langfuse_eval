import { ChevronDown, ChevronUp, Wrench, CheckCircle, AlertCircle, Loader2 } from "lucide-react";
import { useState } from "react";
import type { ToolCall } from "../../types/chat";

interface ToolCallCardProps {
  toolCall: ToolCall;
}

export function ToolCallCard({ toolCall }: ToolCallCardProps) {
  const [expanded, setExpanded] = useState(false);

  const statusIcon = {
    pending: <Loader2 size={12} className="animate-spin text-[var(--text-secondary)]" />,
    running: <Loader2 size={12} className="animate-spin text-[var(--accent)]" />,
    completed: <CheckCircle size={12} className="text-[var(--success)]" />,
    error: <AlertCircle size={12} className="text-[var(--error)]" />,
  }[toolCall.status];

  return (
    <div className="bg-[var(--bg-primary)] rounded-lg border border-[var(--border)] text-xs">
      <button
        onClick={() => setExpanded(!expanded)}
        className="w-full flex items-center gap-2 px-3 py-2 hover:bg-[var(--bg-tertiary)] rounded-lg transition"
      >
        <Wrench size={12} className="text-[var(--accent)]" />
        <span className="font-mono">{toolCall.name}</span>
        {statusIcon}
        <span className="ml-auto">
          {expanded ? <ChevronUp size={12} /> : <ChevronDown size={12} />}
        </span>
      </button>
      {expanded && (
        <div className="px-3 pb-2 space-y-1">
          <div>
            <span className="text-[var(--text-secondary)]">Args:</span>
            <pre className="mt-0.5 bg-[var(--bg-secondary)] rounded p-2 overflow-x-auto">
              {JSON.stringify(toolCall.arguments, null, 2)}
            </pre>
          </div>
          {toolCall.result && (
            <div>
              <span className="text-[var(--text-secondary)]">Result:</span>
              <pre className="mt-0.5 bg-[var(--bg-secondary)] rounded p-2 overflow-x-auto max-h-32">
                {toolCall.result}
              </pre>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
