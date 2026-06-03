import { useState } from "react";
import { BrowserRouter, Routes, Route, Link, useLocation } from "react-router-dom";
import {
  MessageSquare,
  BarChart3,
  ExternalLink,
  PanelLeftClose,
  PanelLeft,
  Plus,
  Search,
  Settings,
  Clock,
} from "lucide-react";
import { ChatPanel } from "./components/chat/ChatPanel";
import { AgentSelector } from "./components/chat/AgentSelector";
import { ModelSelector } from "./components/chat/ModelSelector";
import { ConversationSidebar } from "./components/chat/ConversationSidebar";
import { EvalDashboard } from "./components/eval/EvalDashboard";
import { useChat } from "./hooks/useChat";
import { useAgents } from "./hooks/useAgents";
import { useConversations } from "./hooks/useConversations";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "";
const LANGFUSE_HOST = import.meta.env.VITE_LANGFUSE_HOST || "http://localhost:3000";

function ChatPage() {
  const { agents, selectedAgent, setSelectedAgent } = useAgents();
  const { conversations, activeConversation, setActiveConversation, startNewConversation } =
    useConversations();

  const [provider, setProvider] = useState("anthropic");
  const [model, setModel] = useState("claude-sonnet-4.6");
  const [sidebarOpen, setSidebarOpen] = useState(true);

  const modelConfig = { provider, model, temperature: 0.7 };

  const { messages, isStreaming, sendMessage, stopStreaming } = useChat(
    activeConversation,
    selectedAgent,
    modelConfig
  );

  const handleNewConversation = async () => {
    await startNewConversation(selectedAgent, modelConfig);
  };

  const handleSendMessage = async (content: string) => {
    if (!activeConversation) {
      const newId = await startNewConversation(selectedAgent, modelConfig);
      if (newId) {
        sendMessage(content, newId);
      }
    } else {
      sendMessage(content);
    }
  };

  const agentName = agents.find((a) => a.id === selectedAgent)?.name ?? selectedAgent;

  return (
    <div className="flex flex-1 overflow-hidden">
      {/* ═══════ SIDEBAR ═══════ */}
      <aside
        className={`${
          sidebarOpen ? "w-[280px] min-w-[280px]" : "w-0 min-w-0 overflow-hidden"
        } bg-[var(--bg-secondary)] border-r border-[var(--border)] flex flex-col transition-all duration-500 relative z-10`}
        style={{ transitionTimingFunction: "var(--transition-smooth)" }}
      >
        <div className="flex flex-col h-full p-4 gap-2">
          {/* Sidebar Header — Brand + Toggle */}
          <div className="flex items-center justify-between px-2 pb-4">
            <div className="flex items-center gap-2.5">
              <div
                className="w-[34px] h-[34px] rounded-[10px] grid place-items-center text-[var(--text-inverse)] font-semibold text-base"
                style={{
                  background: "linear-gradient(135deg, var(--accent), #b8893a)",
                  boxShadow: "var(--shadow-glow)",
                }}
              >
                L
              </div>
              <span
                className="text-[1.35rem] tracking-tight text-[var(--text-primary)]"
                style={{ fontFamily: "var(--font-display)", letterSpacing: "-0.02em" }}
              >
                Langfuse
              </span>
            </div>
            <button
              onClick={() => setSidebarOpen(false)}
              className="w-8 h-8 border border-[var(--border)] bg-transparent text-[var(--text-secondary)] rounded-[var(--radius-sm)] cursor-pointer grid place-items-center transition-all duration-200 hover:bg-[var(--bg-hover)] hover:text-[var(--text-primary)] hover:border-[var(--border-hover)]"
              title="Close sidebar"
            >
              <PanelLeftClose size={16} />
            </button>
          </div>

          {/* New Chat Button */}
          <button
            onClick={handleNewConversation}
            className="flex items-center gap-2.5 px-3.5 py-3 rounded-[var(--radius-md)] border cursor-pointer transition-all duration-250 text-sm font-medium tracking-wide"
            style={{
              background: "var(--accent-soft)",
              borderColor: "var(--border-accent)",
              color: "var(--accent)",
            }}
            onMouseEnter={(e) => {
              e.currentTarget.style.background = "var(--accent-mid)";
              e.currentTarget.style.borderColor = "var(--accent)";
              e.currentTarget.style.transform = "translateY(-1px)";
              e.currentTarget.style.boxShadow = "var(--shadow-glow)";
            }}
            onMouseLeave={(e) => {
              e.currentTarget.style.background = "var(--accent-soft)";
              e.currentTarget.style.borderColor = "var(--border-accent)";
              e.currentTarget.style.transform = "translateY(0)";
              e.currentTarget.style.boxShadow = "none";
            }}
          >
            <Plus size={16} />
            New Conversation
          </button>

          {/* Sidebar Sections */}
          <div className="flex-1 overflow-y-auto mt-2 space-y-5">
            <AgentSelector agents={agents} selectedAgent={selectedAgent} onSelect={setSelectedAgent} />
            <ModelSelector
              provider={provider}
              model={model}
              onProviderChange={setProvider}
              onModelChange={setModel}
            />
            <ConversationSidebar
              conversations={conversations}
              activeConversation={activeConversation}
              onSelect={setActiveConversation}
              onNew={handleNewConversation}
            />
          </div>

          {/* Sidebar Footer — Navigation */}
          <SidebarFooter />
        </div>
      </aside>

      {/* ═══════ MAIN ═══════ */}
      <main className="flex-1 flex flex-col min-w-0 relative">
        {/* Top Bar */}
        <div className="flex items-center justify-between px-5 py-3 border-b border-[var(--border)] bg-[var(--bg-primary)] relative z-5">
          <div className="flex items-center gap-3">
            {!sidebarOpen && (
              <button
                onClick={() => setSidebarOpen(true)}
                className="w-9 h-9 border border-[var(--border)] bg-transparent text-[var(--text-secondary)] rounded-[var(--radius-sm)] cursor-pointer grid place-items-center transition-all duration-200 hover:bg-[var(--bg-hover)] hover:text-[var(--text-primary)]"
                title="Open sidebar"
              >
                <PanelLeft size={18} />
              </button>
            )}
            <button className="flex items-center gap-2 px-3.5 py-[7px] rounded-[var(--radius-md)] border border-[var(--border)] bg-[var(--bg-secondary)] text-[var(--text-primary)] text-[0.855rem] font-medium cursor-pointer transition-all duration-200 hover:border-[var(--border-hover)] hover:bg-[var(--bg-tertiary)]">
              <div className="w-[7px] h-[7px] rounded-full bg-[#34d399]" style={{ boxShadow: "0 0 8px #34d39944" }} />
              {model}
              <svg width="12" height="12" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round"><path d="M3 5l3 3 3-3" /></svg>
            </button>
          </div>
          <div className="flex items-center gap-1.5">
            <button className="w-9 h-9 border border-[var(--border)] bg-transparent text-[var(--text-secondary)] rounded-[var(--radius-sm)] cursor-pointer grid place-items-center transition-all duration-200 hover:bg-[var(--bg-hover)] hover:text-[var(--text-primary)] hover:border-[var(--border-hover)]" title="Search conversations">
              <Search size={16} />
            </button>
          </div>
        </div>

        <ChatPanel
          messages={messages}
          isStreaming={isStreaming}
          onSendMessage={handleSendMessage}
          onStopStreaming={stopStreaming}
          agentName={agentName}
          modelName={model}
          onNewChat={handleNewConversation}
        />
      </main>
    </div>
  );
}

function SidebarFooter() {
  const location = useLocation();

  return (
    <div className="border-t border-[var(--border)] pt-3 flex flex-col gap-0.5">
      <Link
        to="/"
        className={`flex items-center gap-2.5 px-3 py-2.5 rounded-[var(--radius-sm)] cursor-pointer text-[0.855rem] transition-all duration-150 no-underline ${
          location.pathname === "/"
            ? "text-[var(--text-primary)] bg-[var(--bg-hover)]"
            : "text-[var(--text-secondary)] hover:bg-[var(--bg-hover)] hover:text-[var(--text-primary)]"
        }`}
      >
        <MessageSquare size={16} />
        <span>Chat</span>
      </Link>
      <Link
        to="/eval"
        className={`flex items-center gap-2.5 px-3 py-2.5 rounded-[var(--radius-sm)] cursor-pointer text-[0.855rem] transition-all duration-150 no-underline ${
          location.pathname === "/eval"
            ? "text-[var(--text-primary)] bg-[var(--bg-hover)]"
            : "text-[var(--text-secondary)] hover:bg-[var(--bg-hover)] hover:text-[var(--text-primary)]"
        }`}
      >
        <BarChart3 size={16} />
        <span>Evaluations</span>
      </Link>
      <a
        href={LANGFUSE_HOST}
        target="_blank"
        rel="noopener noreferrer"
        className="flex items-center gap-2.5 px-3 py-2.5 rounded-[var(--radius-sm)] cursor-pointer text-[0.855rem] text-[var(--text-secondary)] hover:bg-[var(--bg-hover)] hover:text-[var(--text-primary)] transition-all duration-150 no-underline"
      >
        <ExternalLink size={16} />
        <span>Langfuse Dashboard</span>
      </a>
      <div className="flex items-center gap-2.5 px-3 py-2.5 rounded-[var(--radius-sm)] cursor-pointer text-[0.855rem] text-[var(--text-secondary)] hover:bg-[var(--bg-hover)] hover:text-[var(--text-primary)] transition-all duration-150">
        <div className="w-7 h-7 rounded-full flex-shrink-0 grid place-items-center text-xs font-semibold text-white" style={{ background: "linear-gradient(135deg, #6366f1, #8b5cf6)" }}>
          M
        </div>
        <span>Murugesh</span>
      </div>
    </div>
  );
}

function EvalPage() {
  return (
    <div className="flex flex-1 overflow-hidden">
      <EvalPageSidebar />
      <main className="flex-1 flex flex-col min-w-0 overflow-auto">
        <EvalDashboard />
      </main>
    </div>
  );
}

function EvalPageSidebar() {
  const [sidebarOpen, setSidebarOpen] = useState(true);

  if (!sidebarOpen) {
    return (
      <button
        onClick={() => setSidebarOpen(true)}
        className="absolute top-3 left-3 z-20 w-9 h-9 border border-[var(--border)] bg-[var(--bg-secondary)] text-[var(--text-secondary)] rounded-[var(--radius-sm)] cursor-pointer grid place-items-center transition-all duration-200 hover:bg-[var(--bg-hover)] hover:text-[var(--text-primary)]"
        title="Open sidebar"
      >
        <PanelLeft size={18} />
      </button>
    );
  }

  return (
    <aside className="w-[280px] min-w-[280px] bg-[var(--bg-secondary)] border-r border-[var(--border)] flex flex-col transition-all duration-500 relative z-10" style={{ transitionTimingFunction: "var(--transition-smooth)" }}>
      <div className="flex flex-col h-full p-4 gap-2">
        {/* Header */}
        <div className="flex items-center justify-between px-2 pb-4">
          <div className="flex items-center gap-2.5">
            <div className="w-[34px] h-[34px] rounded-[10px] grid place-items-center text-[var(--text-inverse)] font-semibold text-base" style={{ background: "linear-gradient(135deg, var(--accent), #b8893a)", boxShadow: "var(--shadow-glow)" }}>
              L
            </div>
            <span className="text-[1.35rem] tracking-tight text-[var(--text-primary)]" style={{ fontFamily: "var(--font-display)", letterSpacing: "-0.02em" }}>
              Langfuse
            </span>
          </div>
          <button onClick={() => setSidebarOpen(false)} className="w-8 h-8 border border-[var(--border)] bg-transparent text-[var(--text-secondary)] rounded-[var(--radius-sm)] cursor-pointer grid place-items-center transition-all duration-200 hover:bg-[var(--bg-hover)] hover:text-[var(--text-primary)] hover:border-[var(--border-hover)]" title="Close sidebar">
            <PanelLeftClose size={16} />
          </button>
        </div>

        <div className="flex-1" />

        <SidebarFooter />
      </div>
    </aside>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <div className="h-screen flex">
        <Routes>
          <Route path="/" element={<ChatPage />} />
          <Route path="/eval" element={<EvalPage />} />
        </Routes>
      </div>
    </BrowserRouter>
  );
}
