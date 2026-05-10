import { MessageSquare, Plus, Trash2 } from "lucide-react";
import type { Conversation } from "../../types/chat";

interface ConversationSidebarProps {
  conversations: Conversation[];
  activeConversation: string | null;
  onSelect: (id: string) => void;
  onNew: () => void;
}

export function ConversationSidebar({
  conversations,
  activeConversation,
  onSelect,
  onNew,
}: ConversationSidebarProps) {
  return (
    <div className="space-y-1">
      <div className="flex items-center justify-between px-3">
        <label className="text-xs text-[var(--text-secondary)] uppercase tracking-wider font-medium">
          Conversations
        </label>
        <button
          onClick={onNew}
          className="p-1 rounded hover:bg-[var(--bg-tertiary)] text-[var(--text-secondary)] hover:text-[var(--text-primary)] transition"
          title="New Conversation"
        >
          <Plus size={14} />
        </button>
      </div>
      <div className="space-y-0.5 max-h-60 overflow-y-auto">
        {conversations.length === 0 && (
          <p className="px-3 text-xs text-[var(--text-secondary)] italic">No conversations yet</p>
        )}
        {conversations.map((conv) => (
          <button
            key={conv.id}
            onClick={() => onSelect(conv.id)}
            className={`w-full flex items-center gap-2 px-3 py-2 rounded-lg text-sm transition truncate ${
              activeConversation === conv.id
                ? "bg-[var(--bg-tertiary)] text-[var(--text-primary)]"
                : "hover:bg-[var(--bg-tertiary)] text-[var(--text-secondary)]"
            }`}
          >
            <MessageSquare size={14} className="flex-shrink-0" />
            <span className="truncate">{conv.title}</span>
          </button>
        ))}
      </div>
    </div>
  );
}
