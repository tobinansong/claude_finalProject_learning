import { useState, useEffect, useRef } from "react";
import type { PriceMap } from "@/types";
import { addToWatchlist, removeFromWatchlist } from "@/lib/api";
import Sparkline from "./Sparkline";

interface WatchlistPanelProps {
  tickers: string[];
  prices: PriceMap;
  selectedTicker: string | null;
  onSelectTicker: (ticker: string) => void;
  onWatchlistChange: () => void;
}

export default function WatchlistPanel({
  tickers,
  prices,
  selectedTicker,
  onSelectTicker,
  onWatchlistChange,
}: WatchlistPanelProps) {
  const [newTicker, setNewTicker] = useState("");
  const [adding, setAdding] = useState(false);
  const flashTimers = useRef<Record<string, ReturnType<typeof setTimeout>>>({});
  const [flashMap, setFlashMap] = useState<Record<string, string>>({});

  useEffect(() => {
    const newFlashes: Record<string, string> = {};
    for (const ticker of tickers) {
      const p = prices[ticker];
      if (p && p.direction !== "unchanged") {
        newFlashes[ticker] =
          p.direction === "up" ? "flash-green" : "flash-red";
      }
    }
    if (Object.keys(newFlashes).length > 0) {
      setFlashMap((prev) => ({ ...prev, ...newFlashes }));
      for (const [ticker, cls] of Object.entries(newFlashes)) {
        if (flashTimers.current[ticker]) {
          clearTimeout(flashTimers.current[ticker]);
        }
        flashTimers.current[ticker] = setTimeout(() => {
          setFlashMap((prev) => {
            const copy = { ...prev };
            if (copy[ticker] === cls) delete copy[ticker];
            return copy;
          });
        }, 500);
      }
    }
  }, [prices, tickers]);

  const handleAdd = async () => {
    const ticker = newTicker.trim().toUpperCase();
    if (!ticker) return;
    setAdding(true);
    try {
      await addToWatchlist(ticker);
      setNewTicker("");
      onWatchlistChange();
    } catch {
      // ignore
    } finally {
      setAdding(false);
    }
  };

  const handleRemove = async (ticker: string) => {
    try {
      await removeFromWatchlist(ticker);
      onWatchlistChange();
    } catch {
      // ignore
    }
  };

  return (
    <div className="flex flex-col h-full">
      <div className="flex items-center justify-between px-3 py-2 border-b border-[#30363d]">
        <h2 className="text-xs font-semibold text-[#8b949e] uppercase tracking-wider">
          Watchlist
        </h2>
      </div>
      <div className="flex-1 overflow-y-auto">
        <table className="w-full text-xs">
          <thead>
            <tr className="text-[#8b949e] border-b border-[#30363d]">
              <th className="text-left py-1.5 px-3 font-medium">Symbol</th>
              <th className="text-right py-1.5 px-2 font-medium">Price</th>
              <th className="text-right py-1.5 px-2 font-medium">Chg%</th>
              <th className="py-1.5 px-2 font-medium">Trend</th>
              <th className="py-1.5 px-2 w-6"></th>
            </tr>
          </thead>
          <tbody>
            {tickers.map((ticker) => {
              const p = prices[ticker];
              const price = p?.price ?? 0;
              const prevPrice = p?.prevPrice ?? price;
              const changePct =
                prevPrice > 0
                  ? ((price - prevPrice) / prevPrice) * 100
                  : 0;
              const isSelected = ticker === selectedTicker;

              return (
                <tr
                  key={ticker}
                  onClick={() => onSelectTicker(ticker)}
                  className={`cursor-pointer border-b border-[#30363d]/50 hover:bg-[#1a1a2e] transition-colors ${
                    isSelected ? "bg-[#1a1a2e]" : ""
                  } ${flashMap[ticker] || ""}`}
                >
                  <td className="py-1.5 px-3 font-semibold text-[#ecad0a]">
                    {ticker}
                  </td>
                  <td className="py-1.5 px-2 text-right tabular-nums">
                    {price > 0 ? price.toFixed(2) : "—"}
                  </td>
                  <td
                    className={`py-1.5 px-2 text-right tabular-nums ${
                      changePct > 0
                        ? "text-[#3fb950]"
                        : changePct < 0
                        ? "text-[#f85149]"
                        : "text-[#8b949e]"
                    }`}
                  >
                    {changePct > 0 ? "+" : ""}
                    {changePct.toFixed(2)}%
                  </td>
                  <td className="py-1.5 px-2">
                    <Sparkline data={p?.history || []} />
                  </td>
                  <td className="py-1.5 px-2">
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        handleRemove(ticker);
                      }}
                      className="text-[#8b949e] hover:text-[#f85149] transition-colors"
                      title="Remove"
                    >
                      ×
                    </button>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <div className="flex items-center gap-1 px-3 py-2 border-t border-[#30363d]">
        <input
          type="text"
          value={newTicker}
          onChange={(e) => setNewTicker(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && handleAdd()}
          placeholder="Add ticker..."
          className="flex-1 bg-[#0d1117] border border-[#30363d] rounded px-2 py-1 text-xs text-[#e6edf3] placeholder-[#8b949e] focus:outline-none focus:border-[#209dd7]"
        />
        <button
          onClick={handleAdd}
          disabled={adding}
          className="bg-[#209dd7] text-white px-2 py-1 rounded text-xs hover:bg-[#209dd7]/80 disabled:opacity-50 transition-colors"
        >
          +
        </button>
      </div>
    </div>
  );
}
