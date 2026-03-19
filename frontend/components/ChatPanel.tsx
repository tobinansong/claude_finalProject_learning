import { useState, useRef, useEffect } from "react";
import { sendChatMessage } from "@/lib/api";
import type { ChatResponse } from "@/types";

interface ChatMessage {
  role: "user" | "assistant";
  content: string;
  actions?: ChatResponse;
}

interface ChatPanelProps {
  collapsed: boolean;
  onToggle: () => void;
  onActionsExecuted: () => void;
}

export default function ChatPanel({
  collapsed,
  onToggle,
  onActionsExecuted,
}: ChatPanelProps) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const handleSend = async () => {
    const text = input.trim();
    if (!text || loading) return;

    setInput("");
    setMessages((prev) => [...prev, { role: "user", content: text }]);
    setLoading(true);

    try {
      const response = await sendChatMessage(text);
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: response.message,
          actions: response,
        },
      ]);

      const hasTrades = (response.trades_executed ?? response.trades ?? []).length > 0;
      const hasWatchlistChanges =
        response.watchlist_changes && response.watchlist_changes.length > 0;
      if (hasTrades || hasWatchlistChanges) {
        onActionsExecuted();
      }
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content:
            err instanceof Error
              ? `Error: ${err.message}`
              : "Something went wrong",
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  if (collapsed) {
    return (
      <button
        onClick={onToggle}
        className="fixed right-0 top-1/2 -translate-y-1/2 bg-[#753991] text-white px-2 py-4 rounded-l text-xs font-bold writing-mode-vertical z-50"
        style={{ writingMode: "vertical-rl" }}
      >
        AI Chat
      </button>
    );
  }

  return (
    <div className="flex flex-col h-full bg-[#161b22] border-l border-[#30363d]">
      <div className="flex items-center justify-between px-3 py-2 border-b border-[#30363d]">
        <h2 className="text-xs font-semibold text-[#8b949e] uppercase tracking-wider">
          AI Assistant
        </h2>
        <button
          onClick={onToggle}
          className="text-[#8b949e] hover:text-[#e6edf3] text-sm transition-colors"
        >
          ×
        </button>
      </div>
      <div className="flex-1 overflow-y-auto p-3 space-y-3">
        {messages.length === 0 && (
          <div className="text-[#8b949e] text-xs text-center mt-8">
            Ask about your portfolio, request analysis, or have me execute
            trades.
          </div>
        )}
        {messages.map((msg, i) => (
          <div key={i}>
            <div
              className={`text-xs rounded px-3 py-2 max-w-[90%] ${
                msg.role === "user"
                  ? "bg-[#209dd7]/20 text-[#e6edf3] ml-auto"
                  : "bg-[#1a1a2e] text-[#e6edf3]"
              }`}
            >
              <div className="whitespace-pre-wrap">{msg.content}</div>
            </div>
            {((msg.actions?.trades_executed ?? msg.actions?.trades) ?? []).length > 0 && (
              <div className="flex flex-wrap gap-1 mt-1">
                {(msg.actions?.trades_executed ?? msg.actions?.trades ?? []).map((t, j) => (
                  <span
                    key={j}
                    className={`text-[10px] px-1.5 py-0.5 rounded font-medium ${
                      t.error
                        ? "bg-[#f85149]/20 text-[#f85149]"
                        : t.side === "buy"
                        ? "bg-[#209dd7]/20 text-[#209dd7]"
                        : "bg-[#f85149]/20 text-[#f85149]"
                    }`}
                  >
                    {t.error
                      ? `Failed: ${t.ticker}`
                      : `${t.side.toUpperCase()} ${t.quantity} ${t.ticker}${t.price ? ` @ $${t.price.toFixed(2)}` : ""}`}
                  </span>
                ))}
              </div>
            )}
            {msg.actions?.watchlist_changes &&
              msg.actions.watchlist_changes.length > 0 && (
                <div className="flex flex-wrap gap-1 mt-1">
                  {msg.actions.watchlist_changes.map((w, j) => (
                    <span
                      key={j}
                      className="text-[10px] px-1.5 py-0.5 rounded bg-[#ecad0a]/20 text-[#ecad0a] font-medium"
                    >
                      {w.action === "add" ? "+" : "-"} {w.ticker}
                    </span>
                  ))}
                </div>
              )}
          </div>
        ))}
        {loading && (
          <div className="flex items-center gap-2 text-[#8b949e] text-xs">
            <div className="w-3 h-3 border-2 border-[#753991] border-t-transparent rounded-full animate-spin" />
            Thinking...
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>
      <div className="flex items-center gap-2 px-3 py-2 border-t border-[#30363d]">
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && handleSend()}
          placeholder="Ask the AI..."
          disabled={loading}
          className="flex-1 bg-[#0d1117] border border-[#30363d] rounded px-2 py-1.5 text-xs text-[#e6edf3] placeholder-[#8b949e] focus:outline-none focus:border-[#753991] disabled:opacity-50"
        />
        <button
          onClick={handleSend}
          disabled={loading || !input.trim()}
          className="bg-[#753991] text-white px-3 py-1.5 rounded text-xs font-semibold hover:bg-[#753991]/80 disabled:opacity-50 transition-colors"
        >
          Send
        </button>
      </div>
    </div>
  );
}
