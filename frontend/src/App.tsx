import { useState } from "react";
import { BrowserRouter, Routes, Route, Link, useLocation } from "react-router-dom";
import { CopilotKit } from "@copilotkit/react-core";
import { MessageSquare, BarChart3, ExternalLink } from "lucide-react";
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

function Navigation() {
  const location = useLocation();
  return (
    <nav className="flex items-center gap-1 px-3 py-2 border-b border-[var(--border)] bg-[var(--bg-secondary)]">
      <Link
        to="/"
        className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm transition ${
          location.pathname === "/"
            ? "bg-[var(--accent)] text-white"
            : "text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-tertiary)]"
        }`}
      >
        <MessageSquare size={14} /> Chat
      </Link>
      <Link
        to="/eval"
        className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm transition ${
          location.pathname === "/eval"
            ? "bg-[var(--accent)] text-white"
            : "text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-tertiary)]"
        }`}
      >
        <BarChart3 size={14} /> Evaluations
      </Link>
      <a
        href={LANGFUSE_HOST}
        target="_blank"
        rel="noopener noreferrer"
        className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-tertiary)] transition ml-auto"
      >
        <ExternalLink size={14} /> Langfuse
      </a>
    </nav>
  );
}

function ChatPage() {
  const { agents, selectedAgent, setSelectedAgent } = useAgents();
  const { conversations, activeConversation, setActiveConversation, startNewConversation } =
    useConversations();

  const [provider, setProvider] = useState("openai");
  const [model, setModel] = useState("gpt-4o");

  const modelConfig = { provider, model, temperature: 0.7 };

  const { messages, isStreaming, sendMessage, stopStreaming } = useChat(
    activeConversation,
    selectedAgent,
    modelConfig
  );

  const handleNewConversation = async () => {
    await startNewConversation(selectedAgent, modelConfig);
  };

  const agentName = agents.find((a) => a.id === selectedAgent)?.name ?? selectedAgent;

  return (
    <div className="flex flex-1 overflow-hidden">
      {/* Sidebar */}
      <aside className="w-64 bg-[var(--bg-secondary)] border-r border-[var(--border)] flex flex-col py-4 space-y-6 overflow-y-auto">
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
      </aside>

      {/* Main chat */}
      <main className="flex-1 flex flex-col">
        <ChatPanel
          messages={messages}
          isStreaming={isStreaming}
          onSendMessage={sendMessage}
          onStopStreaming={stopStreaming}
          agentName={agentName}
          modelName={model}
        />
      </main>
    </div>
  );
}

export default function App() {
  return (
    <CopilotKit runtimeUrl={`${API_BASE}/api/copilotkit`}>
      <BrowserRouter>
        <div className="h-screen flex flex-col">
          <Navigation />
          <Routes>
            <Route path="/" element={<ChatPage />} />
            <Route path="/eval" element={<EvalDashboard />} />
          </Routes>
        </div>
      </BrowserRouter>
    </CopilotKit>
  );
}
