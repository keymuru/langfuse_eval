import React, { useState, useRef, useEffect, useCallback } from "react";
import {
  Send,
  Square,
  User,
  Copy,
  Check,
  ArrowDown,
  ThumbsUp,
  ThumbsDown,
  RotateCcw,
  Paperclip,
} from "lucide-react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import type { Message } from "../../types/chat";
import { ToolCallCard } from "./ToolCallCard";
import { CodeBlock } from "./CodeBlock";

interface ChatPanelProps {
  messages: Message[];
  isStreaming: boolean;
  onSendMessage: (content: string) => void;
  onStopStreaming: () => void;
  agentName: string;
  modelName: string;
  onNewChat?: () => void;
}

const SUGGESTIONS = [
  { icon: "\u26A1", title: "Automate data cleaning", desc: "Write a Python script for CSVs", prompt: "Help me write a Python script to automate data cleaning" },
  { icon: "\uD83D\uDCE1", title: "REST vs GraphQL", desc: "Compare API architectures", prompt: "Explain the difference between REST and GraphQL APIs" },
  { icon: "\uD83C\uDFA8", title: "Landing page design", desc: "Responsive SaaS layout ideas", prompt: "Design a responsive landing page layout for a SaaS product" },
  { icon: "\u2708\uFE0F", title: "Plan a trip to Japan", desc: "7-day itinerary with budget", prompt: "Help me plan a 7-day trip to Japan with a budget breakdown" },
];

export function ChatPanel({
  messages,
  isStreaming,
  onSendMessage,
  onStopStreaming,
  agentName,
  modelName,
  onNewChat,
}: ChatPanelProps) {
  const [input, setInput] = useState("");
  const [showScrollBtn, setShowScrollBtn] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const scrollContainerRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  const scrollToBottom = useCallback(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, []);

  useEffect(() => {
    scrollToBottom();
  }, [messages, scrollToBottom]);

  useEffect(() => {
    const el = scrollContainerRef.current;
    if (!el) return;
    const handleScroll = () => {
      const distFromBottom = el.scrollHeight - el.scrollTop - el.clientHeight;
      setShowScrollBtn(distFromBottom > 100);
    };
    el.addEventListener("scroll", handleScroll);
    return () => el.removeEventListener("scroll", handleScroll);
  }, []);

  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = "auto";
      textareaRef.current.style.height = Math.min(textareaRef.current.scrollHeight, 180) + "px";
    }
  }, [input]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (input.trim() && !isStreaming) {
      onSendMessage(input);
      setInput("");
      if (textareaRef.current) textareaRef.current.style.height = "auto";
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e);
    }
  };

  const handleSuggestion = (prompt: string) => {
    onSendMessage(prompt);
  };

  const isEmpty = messages.length === 0;

  return (
    <div className="flex flex-col flex-1 overflow-hidden relative">
      {/* Chat Area */}
      <div ref={scrollContainerRef} className="flex-1 overflow-y-auto flex flex-col">
        {isEmpty ? (
          <WelcomeScreen
            agentName={agentName}
            suggestions={SUGGESTIONS}
            onSuggestion={handleSuggestion}
          />
        ) : (
          <div className="flex-1 overflow-y-auto pb-6">
            {messages.map((msg, i) => (
              <MessageRow key={msg.id} message={msg} isLast={i === messages.length - 1} isStreaming={isStreaming} />
            ))}
            {isStreaming && messages[messages.length - 1]?.role !== "assistant" && (
              <div className="py-6 animate-msg-in">
                <div className="max-w-[740px] mx-auto px-6 flex gap-4">
                  <AvatarAI />
                  <div className="flex-1 pt-1">
                    <div className="text-[0.78rem] font-semibold mb-1.5 text-[var(--text-secondary)] capitalize tracking-wide">
                      Langfuse
                    </div>
                    <div className="thinking-dots">
                      <span /><span /><span />
                    </div>
                  </div>
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>
        )}
      </div>

      {/* Scroll to bottom */}
      {showScrollBtn && (
        <button
          onClick={scrollToBottom}
          className="absolute bottom-32 left-1/2 -translate-x-1/2 p-2.5 rounded-full bg-[var(--bg-tertiary)] border border-[var(--border)] text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-hover)] shadow-lg transition-all duration-200 animate-fade-in z-10"
        >
          <ArrowDown size={16} />
        </button>
      )}

      {/* Input Area */}
      <div className="flex-shrink-0 px-6 pb-6 flex flex-col items-center">
        <div className="max-w-[740px] w-full">
          <form onSubmit={handleSubmit}>
            <div className="glass-input rounded-[var(--radius-lg)] px-3.5 py-2.5 flex items-end gap-2">
              <button
                type="button"
                className="flex-shrink-0 w-[34px] h-[34px] border-none bg-transparent text-[var(--text-tertiary)] rounded-lg cursor-pointer grid place-items-center transition-all duration-150 hover:bg-[var(--bg-hover)] hover:text-[var(--text-primary)] mb-0.5"
                title="Attach file"
              >
                <Paperclip size={18} />
              </button>
              <textarea
                ref={textareaRef}
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={handleKeyDown}
                placeholder="Message Langfuse..."
                rows={1}
                autoFocus
                className="flex-1 bg-transparent resize-none outline-none text-[var(--text-primary)] placeholder:text-[var(--text-tertiary)] text-[0.925rem] leading-relaxed max-h-[180px] min-h-[24px] py-1.5"
                style={{ fontFamily: "var(--font-body)" }}
              />
              {isStreaming ? (
                <button
                  type="button"
                  onClick={onStopStreaming}
                  className="flex-shrink-0 w-[38px] h-[38px] border-none bg-[var(--accent)] text-[var(--text-inverse)] rounded-[12px] cursor-pointer grid place-items-center transition-all duration-250 hover:bg-[var(--accent-hover)] hover:scale-105 active:scale-95 mb-0.5"
                  style={{ boxShadow: "var(--shadow-glow)" }}
                  title="Stop generating"
                >
                  <Square size={14} fill="currentColor" />
                </button>
              ) : (
                <button
                  type="submit"
                  disabled={!input.trim()}
                  className="flex-shrink-0 w-[38px] h-[38px] border-none bg-[var(--accent)] text-[var(--text-inverse)] rounded-[12px] cursor-pointer grid place-items-center transition-all duration-250 hover:bg-[var(--accent-hover)] hover:scale-105 active:scale-95 disabled:opacity-30 disabled:cursor-not-allowed disabled:transform-none mb-0.5"
                  title="Send message"
                >
                  <Send size={14} />
                </button>
              )}
            </div>
          </form>
          <div className="flex items-center justify-center pt-2.5 gap-1">
            <span className="text-[0.7rem] text-[var(--text-tertiary)]">
              Langfuse may produce inaccurate information. Verify important details.
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}

/* ─── Welcome Screen ─────────────────────────────────────── */

function WelcomeScreen({
  agentName,
  suggestions,
  onSuggestion,
}: {
  agentName: string;
  suggestions: typeof SUGGESTIONS;
  onSuggestion: (prompt: string) => void;
}) {
  return (
    <div className="flex-1 flex flex-col items-center justify-center px-5 py-10 gap-9 animate-fade-in-up">
      {/* Floating Logo */}
      <div
        className="w-16 h-16 rounded-[18px] grid place-items-center text-[28px] text-[var(--text-inverse)] font-bold animate-logo-float"
        style={{
          background: "linear-gradient(135deg, var(--accent), #b8893a, #c49d48)",
          boxShadow: "var(--shadow-glow), 0 8px 32px #d4a85320",
        }}
      >
        L
      </div>

      {/* Welcome Text */}
      <div className="text-center flex flex-col gap-2.5">
        <h1
          className="text-[2.2rem] leading-tight text-[var(--text-primary)]"
          style={{ fontFamily: "var(--font-display)", letterSpacing: "-0.03em" }}
        >
          How can I help you <em className="text-[var(--accent)]" style={{ fontStyle: "italic" }}>today?</em>
        </h1>
        <p className="text-[0.95rem] text-[var(--text-secondary)] max-w-[440px] leading-relaxed">
          Start a conversation with Langfuse AI — your intelligent companion for ideas, code, writing, and more.
        </p>
      </div>

      {/* Suggestion Grid */}
      <div className="grid grid-cols-2 gap-2.5 max-w-[580px] w-full suggestion-grid-responsive">
        {suggestions.map((s, i) => (
          <button
            key={i}
            onClick={() => onSuggestion(s.prompt)}
            className="suggestion-card flex flex-col gap-1.5 group"
            style={{ animationDelay: `${150 + i * 100}ms`, animation: `fadeInUp 0.5s var(--transition-smooth) both` }}
          >
            <span className="text-[1.1rem]" style={{ filter: "grayscale(0.3)" }}>{s.icon}</span>
            <span className="text-[0.845rem] font-medium text-[var(--text-primary)] leading-snug">{s.title}</span>
            <span className="text-[0.76rem] text-[var(--text-tertiary)] leading-snug">{s.desc}</span>
          </button>
        ))}
      </div>
    </div>
  );
}

/* ─── Message Row ─────────────────────────────────────────── */

function MessageRow({
  message,
  isLast,
  isStreaming,
}: {
  message: Message;
  isLast: boolean;
  isStreaming: boolean;
}) {
  const isUser = message.role === "user";

  return (
    <div className="message-row py-6 animate-msg-in">
      <div className="max-w-[740px] mx-auto px-6 flex gap-4">
        {isUser ? <AvatarUser /> : <AvatarAI />}
        <div className="flex-1 min-w-0">
          {/* Role label */}
          <div className="text-[0.78rem] font-semibold mb-1.5 text-[var(--text-secondary)] capitalize tracking-wide">
            {isUser ? "You" : message.agent_id ?? "Langfuse"}
          </div>

          {/* Content */}
          <div className={`message-content ${isLast && isStreaming && !isUser ? "streaming-cursor" : ""}`}>
            {isUser ? (
              <p className="whitespace-pre-wrap">{message.content}</p>
            ) : (
              <ReactMarkdown
                remarkPlugins={[remarkGfm]}
                components={{
                  code({ className, children, ...props }) {
                    const match = /language-(\w+)/.exec(className || "");
                    const codeString = String(children).replace(/\n$/, "");
                    if (match) {
                      return <CodeBlock language={match[1]} code={codeString} />;
                    }
                    return <code className={className} {...props}>{children}</code>;
                  },
                }}
              >
                {message.content}
              </ReactMarkdown>
            )}
          </div>

          {/* Tool calls */}
          {message.tool_calls && message.tool_calls.length > 0 && (
            <div className="mt-3 space-y-2">
              {message.tool_calls.map((tc) => (
                <ToolCallCard key={tc.id} toolCall={tc} />
              ))}
            </div>
          )}

          {/* Actions */}
          {!isUser && message.content && (
            <MessageActions
              message={message}
              showMeta={!isStreaming || !isLast}
            />
          )}
        </div>
      </div>
    </div>
  );
}

/* ─── Avatars ─────────────────────────────────────────────── */

function AvatarAI() {
  return (
    <div
      className="w-8 h-8 rounded-[10px] flex-shrink-0 grid place-items-center text-[0.8rem] font-semibold text-[var(--text-inverse)] mt-0.5"
      style={{ background: "linear-gradient(135deg, var(--accent), #b8893a)" }}
    >
      L
    </div>
  );
}

function AvatarUser() {
  return (
    <div
      className="w-8 h-8 rounded-[10px] flex-shrink-0 grid place-items-center text-[0.8rem] font-semibold text-white mt-0.5"
      style={{ background: "linear-gradient(135deg, #6366f1, #8b5cf6)" }}
    >
      M
    </div>
  );
}

/* ─── Message Actions ─────────────────────────────────────── */

function MessageActions({ message, showMeta }: { message: Message; showMeta: boolean }) {
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    await navigator.clipboard.writeText(message.content);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="msg-actions flex items-center gap-1 mt-2.5">
      <button
        onClick={handleCopy}
        className="w-[30px] h-[30px] border-none bg-transparent text-[var(--text-tertiary)] rounded-md cursor-pointer grid place-items-center transition-all duration-150 hover:bg-[var(--bg-hover)] hover:text-[var(--text-primary)]"
        title="Copy"
      >
        {copied ? <Check size={14} className="text-[var(--success)]" /> : <Copy size={14} />}
      </button>
      <button className="w-[30px] h-[30px] border-none bg-transparent text-[var(--text-tertiary)] rounded-md cursor-pointer grid place-items-center transition-all duration-150 hover:bg-[var(--bg-hover)] hover:text-[var(--text-primary)]" title="Thumbs up">
        <ThumbsUp size={14} />
      </button>
      <button className="w-[30px] h-[30px] border-none bg-transparent text-[var(--text-tertiary)] rounded-md cursor-pointer grid place-items-center transition-all duration-150 hover:bg-[var(--bg-hover)] hover:text-[var(--text-primary)]" title="Thumbs down">
        <ThumbsDown size={14} />
      </button>
      <button className="w-[30px] h-[30px] border-none bg-transparent text-[var(--text-tertiary)] rounded-md cursor-pointer grid place-items-center transition-all duration-150 hover:bg-[var(--bg-hover)] hover:text-[var(--text-primary)]" title="Regenerate">
        <RotateCcw size={14} />
      </button>

      {showMeta && (
        <div className="flex items-center gap-3 ml-2 text-[11px] text-[var(--text-tertiary)]">
          {message.tokens_used && <span>{message.tokens_used} tokens</span>}
          {message.latency_ms && <span>{message.latency_ms}ms</span>}
          {message.model && <span>{message.model}</span>}
        </div>
      )}
    </div>
  );
}
