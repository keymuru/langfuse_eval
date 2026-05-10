interface ModelSelectorProps {
  provider: string;
  model: string;
  onProviderChange: (provider: string) => void;
  onModelChange: (model: string) => void;
}

const PROVIDERS: Record<string, string[]> = {
  openai: ["gpt-4o", "gpt-4o-mini", "gpt-4.1", "gpt-4.1-mini", "o3-mini"],
  anthropic: ["claude-sonnet-4-20250514", "claude-haiku-4-20250414", "claude-opus-4-20250514"],
  google: ["gemini-2.0-flash", "gemini-2.5-pro", "gemini-2.5-flash"],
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
      <label className="text-xs text-[var(--text-secondary)] uppercase tracking-wider font-medium px-3">
        Model
      </label>
      <div className="px-3 space-y-2">
        <select
          value={provider}
          onChange={(e) => {
            onProviderChange(e.target.value);
            const newModels = PROVIDERS[e.target.value] ?? [];
            if (newModels.length > 0) onModelChange(newModels[0]);
          }}
          className="w-full bg-[var(--bg-tertiary)] text-[var(--text-primary)] text-sm rounded-lg px-3 py-1.5 outline-none border border-[var(--border)]"
        >
          {Object.keys(PROVIDERS).map((p) => (
            <option key={p} value={p}>
              {p.charAt(0).toUpperCase() + p.slice(1)}
            </option>
          ))}
        </select>
        <select
          value={model}
          onChange={(e) => onModelChange(e.target.value)}
          className="w-full bg-[var(--bg-tertiary)] text-[var(--text-primary)] text-sm rounded-lg px-3 py-1.5 outline-none border border-[var(--border)]"
        >
          {models.map((m) => (
            <option key={m} value={m}>
              {m}
            </option>
          ))}
        </select>
      </div>
    </div>
  );
}
