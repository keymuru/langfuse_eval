import { Bot, Cpu, Globe, FileCode, Database } from "lucide-react";
import type { Agent } from "../../types/chat";

interface AgentSelectorProps {
  agents: Agent[];
  selectedAgent: string;
  onSelect: (agentId: string) => void;
}

const agentIcons: Record<string, React.ReactNode> = {
  general_chat: <Bot size={16} />,
  web_search: <Globe size={16} />,
  code_execution: <FileCode size={16} />,
  rag: <Database size={16} />,
};

export function AgentSelector({ agents, selectedAgent, onSelect }: AgentSelectorProps) {
  return (
    <div className="space-y-1">
      <label className="text-xs text-[var(--text-secondary)] uppercase tracking-wider font-medium px-3">
        Agent
      </label>
      <div className="space-y-0.5">
        {agents.map((agent) => (
          <button
            key={agent.id}
            onClick={() => onSelect(agent.id)}
            className={`w-full flex items-center gap-2 px-3 py-2 rounded-lg text-sm transition ${
              selectedAgent === agent.id
                ? "bg-[var(--accent)] text-white"
                : "hover:bg-[var(--bg-tertiary)] text-[var(--text-secondary)]"
            }`}
          >
            {agentIcons[agent.id] ?? <Cpu size={16} />}
            <span>{agent.name}</span>
          </button>
        ))}
      </div>
    </div>
  );
}
