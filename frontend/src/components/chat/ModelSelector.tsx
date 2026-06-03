import { ChevronDown } from "lucide-react";

interface ModelSelectorProps {
  provider: string;
  model: string;
  onProviderChange: (provider: string) => void;
  onModelChange: (model: string) => void;
}

const PROVIDERS: Record<string, string[]> = {
  anthropic: ["claude-sonnet-4.6", "claude-opus-4.6", "claude-sonnet-4.5", "claude-opus-4.5", "claude-haiku-4.5"],
  openai: ["gpt-5.4", "gpt-5.2", "gpt-5-mini", "gpt-4.1"],
};

export function ModelSelector({
  provider,
  model,
  onProviderChange,
  onModelChange,
}: ModelSelectorProps) {
  const models = PROVIDERS[provider] ?? [];

  return (
    <div className="space-y-2">
      <label className="text-[0.7rem] font-semibold uppercase tracking-[0.1em] text-[var(--text-tertiary)] px-2.5 block">
        Model
      </label>
      <div className="space-y-2">
        <div className="relative">
          <select
            value={provider}
            onChange={(e) => {
              onProviderChange(e.target.value);
              const newModels = PROVIDERS[e.target.value] ?? [];
              if (newModels.length > 0) onModelChange(newModels[0]);
            }}
            className="w-full appearance-none bg-[var(--bg-tertiary)] text-[var(--text-primary)] text-[0.855rem] rounded-[var(--radius-sm)] px-3 py-2.5 outline-none border border-[var(--border)] hover:border-[var(--border-hover)] focus:border-[var(--accent)] transition-colors duration-150 cursor-pointer"
            style={{ fontFamily: "var(--font-body)" }}
          >
            {Object.keys(PROVIDERS).map((p) => (
              <option key={p} value={p}>
                {p.charAt(0).toUpperCase() + p.slice(1)}
              </option>
            ))}
          </select>
          <ChevronDown size={14} className="absolute right-3 top-1/2 -translate-y-1/2 text-[var(--text-secondary)] pointer-events-none" />
        </div>
        <div className="relative">
          <select
            value={model}
            onChange={(e) => onModelChange(e.target.value)}
            className="w-full appearance-none bg-[var(--bg-tertiary)] text-[var(--text-primary)] text-[0.855rem] rounded-[var(--radius-sm)] px-3 py-2.5 outline-none border border-[var(--border)] hover:border-[var(--border-hover)] focus:border-[var(--accent)] transition-colors duration-150 cursor-pointer"
            style={{ fontFamily: "var(--font-body)" }}
          >
            {models.map((m) => (
              <option key={m} value={m}>
                {m}
              </option>
            ))}
          </select>
          <ChevronDown size={14} className="absolute right-3 top-1/2 -translate-y-1/2 text-[var(--text-secondary)] pointer-events-none" />
        </div>
      </div>
    </div>
  );
}
