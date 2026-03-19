import { useState } from "react";
import { executeTrade } from "@/lib/api";

interface TradeBarProps {
  onTradeComplete: () => void;
}

export default function TradeBar({ onTradeComplete }: TradeBarProps) {
  const [ticker, setTicker] = useState("");
  const [quantity, setQuantity] = useState("");
  const [message, setMessage] = useState<{
    text: string;
    type: "success" | "error";
  } | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleTrade = async (side: "buy" | "sell") => {
    const t = ticker.trim().toUpperCase();
    const q = parseFloat(quantity);
    if (!t || !q || q <= 0) {
      setMessage({ text: "Enter valid ticker and quantity", type: "error" });
      return;
    }

    setSubmitting(true);
    setMessage(null);
    try {
      const result = await executeTrade({ ticker: t, quantity: q, side });
      setMessage({
        text: `${side === "buy" ? "Bought" : "Sold"} ${result.quantity} ${result.ticker} @ $${result.price.toFixed(2)}`,
        type: "success",
      });
      setTicker("");
      setQuantity("");
      onTradeComplete();
    } catch (err) {
      setMessage({
        text: err instanceof Error ? err.message : "Trade failed",
        type: "error",
      });
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="flex items-center gap-2 px-3 py-2 bg-[#161b22] border-t border-[#30363d]">
      <input
        type="text"
        value={ticker}
        onChange={(e) => setTicker(e.target.value)}
        placeholder="Ticker"
        className="w-20 bg-[#0d1117] border border-[#30363d] rounded px-2 py-1.5 text-xs text-[#e6edf3] placeholder-[#8b949e] focus:outline-none focus:border-[#209dd7] uppercase"
      />
      <input
        type="number"
        value={quantity}
        onChange={(e) => setQuantity(e.target.value)}
        placeholder="Qty"
        min="0"
        step="1"
        className="w-20 bg-[#0d1117] border border-[#30363d] rounded px-2 py-1.5 text-xs text-[#e6edf3] placeholder-[#8b949e] focus:outline-none focus:border-[#209dd7]"
      />
      <button
        onClick={() => handleTrade("buy")}
        disabled={submitting}
        className="bg-[#209dd7] text-white px-3 py-1.5 rounded text-xs font-semibold hover:bg-[#209dd7]/80 disabled:opacity-50 transition-colors"
      >
        Buy
      </button>
      <button
        onClick={() => handleTrade("sell")}
        disabled={submitting}
        className="bg-[#f85149] text-white px-3 py-1.5 rounded text-xs font-semibold hover:bg-[#f85149]/80 disabled:opacity-50 transition-colors"
      >
        Sell
      </button>
      {message && (
        <span
          className={`text-xs ml-2 ${
            message.type === "success" ? "text-[#3fb950]" : "text-[#f85149]"
          }`}
        >
          {message.text}
        </span>
      )}
    </div>
  );
}
