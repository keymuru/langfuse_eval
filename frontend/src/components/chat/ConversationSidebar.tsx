import { MessageSquare, Clock } from "lucide-react";
import type { Conversation } from "../../types/chat";

interface ConversationSidebarProps {
  conversations: Conversation[];
  activeConversation: string | null;
  onSelect: (id: string) => void;
  onNew: () => void;
}

function formatRelativeDate(dateStr: string): string {
  const date = new Date(dateStr);
  const now = new Date();
  const diffMs = now.getTime() - date.getTime();
  const diffMin = Math.floor(diffMs / 60000);
  const diffHr = Math.floor(diffMs / 3600000);
  const diffDay = Math.floor(diffMs / 86400000);

  if (diffMin < 1) return "Just now";
  if (diffMin < 60) return `${diffMin}m ago`;
  if (diffHr < 24) return `${diffHr}h ago`;
  if (diffDay < 7) return `${diffDay}d ago`;
  return date.toLocaleDateString("en-US", { month: "short", day: "numeric" });
}

function groupConversations(convs: Conversation[]) {
  const today: Conversation[] = [];
  const yesterday: Conversation[] = [];
  const older: Conversation[] = [];

  const now = new Date();
  const todayStart = new Date(now.getFullYear(), now.getMonth(), now.getDate());
  const yesterdayStart = new Date(todayStart.getTime() - 86400000);

  for (const c of convs) {
    const d = new Date(c.updated_at || c.created_at);
    if (d >= todayStart) today.push(c);
    else if (d >= yesterdayStart) yesterday.push(c);
    else older.push(c);
  }

  return { today, yesterday, older };
}

export function ConversationSidebar({
  conversations,
  activeConversation,
  onSelect,
  onNew,
}: ConversationSidebarProps) {
  const { today, yesterday, older } = groupConversations(conversations);

  return (
    <div className="space-y-1">
      <label className="text-[0.7rem] font-semibold uppercase tracking-[0.1em] text-[var(--text-tertiary)] px-2.5 py-3 block">
        History
      </label>

      {conversations.length === 0 && (
        <div className="px-1 py-4 text-center">
          <Clock size={20} className="mx-auto mb-2 text-[var(--text-tertiary)] opacity-50" />
          <p className="text-xs text-[var(--text-tertiary)]">No conversations yet</p>
        </div>
      )}

      <div className="flex flex-col gap-0.5 max-h-[320px] overflow-y-auto">
        {today.length > 0 && (
          <ConvGroup label="Today" convs={today} activeConversation={activeConversation} onSelect={onSelect} />
        )}
        {yesterday.length > 0 && (
          <ConvGroup label="Yesterday" convs={yesterday} activeConversation={activeConversation} onSelect={onSelect} />
        )}
        {older.length > 0 && (
          <ConvGroup label="Previous" convs={older} activeConversation={activeConversation} onSelect={onSelect} />
        )}
      </div>
    </div>
  );
}

function ConvGroup({
  label,
  convs,
  activeConversation,
  onSelect,
}: {
  label: string;
  convs: Conversation[];
  activeConversation: string | null;
  onSelect: (id: string) => void;
}) {
  return (
    <div>
      <p className="text-[0.7rem] font-semibold uppercase tracking-[0.1em] text-[var(--text-tertiary)] px-2.5 pt-3 pb-1.5">
        {label}
      </p>
      <div className="flex flex-col gap-0.5">
        {convs.map((conv, i) => (
          <button
            key={conv.id}
            onClick={() => onSelect(conv.id)}
            className={`conv-item w-full animate-slide-in-left ${
              activeConversation === conv.id
                ? "active text-[var(--text-primary)]"
                : "text-[var(--text-secondary)]"
            }`}
            style={{ animationDelay: `${i * 50}ms` }}
          >
            <svg width="16" height="16" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" className="flex-shrink-0 opacity-50">
              <path d="M3 4h10M3 8h7M3 12h9" />
            </svg>
            <span className="truncate flex-1 text-left">{conv.title}</span>
          </button>
        ))}
      </div>
    </div>
  );
}
