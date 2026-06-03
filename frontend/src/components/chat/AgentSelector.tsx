import { Bot, Cpu, Globe, FileCode, Database } from "lucide-react";
import type { Agent } from "../../types/chat";

interface AgentSelectorProps {
  agents: Agent[];
  selectedAgent: string;
  onSelect: (agentId: string) => void;
}

const agentIcons: Record<string, React.ReactNode> = {
  general_chat: <Bot size={15} />,
  web_search: <Globe size={15} />,
  code_execution: <FileCode size={15} />,
  rag: <Database size={15} />,
};

export function AgentSelector({ agents, selectedAgent, onSelect }: AgentSelectorProps) {
  return (
    <div className="space-y-2">
      <label className="text-[0.7rem] font-semibold uppercase tracking-[0.1em] text-[var(--text-tertiary)] px-2.5 block">
        Agent
      </label>
      <div className="flex flex-col gap-0.5">
        {agents.map((agent) => (
          <button
            key={agent.id}
            onClick={() => onSelect(agent.id)}
            className={`w-full flex items-center gap-2.5 px-3 py-2.5 rounded-[var(--radius-sm)] text-[0.855rem] transition-all duration-150 border border-transparent relative ${
              selectedAgent === agent.id
                ? "bg-[var(--bg-tertiary)] text-[var(--text-primary)] font-medium border-[var(--border-hover)]"
                : "hover:bg-[var(--bg-hover)] text-[var(--text-secondary)]"
            }`}
          >
            {selectedAgent === agent.id && (
              <span className="absolute left-[-1px] top-1/2 -translate-y-1/2 w-[2px] h-[18px] bg-[var(--accent)] rounded-sm" />
            )}
            <span className={selectedAgent === agent.id ? "text-[var(--accent)]" : ""}>
              {agentIcons[agent.id] ?? <Cpu size={15} />}
            </span>
            <span>{agent.name}</span>
          </button>
        ))}
      </div>
    </div>
  );
}
