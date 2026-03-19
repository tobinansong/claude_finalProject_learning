import { useState, useEffect, useCallback } from "react";
import Head from "next/head";
import { useSSE } from "@/hooks/useSSE";
import { fetchPortfolio, fetchWatchlist } from "@/lib/api";
import type { Portfolio, WatchlistItem } from "@/types";
import Header from "@/components/Header";
import WatchlistPanel from "@/components/WatchlistPanel";
import MainChart from "@/components/MainChart";
import PortfolioHeatmap from "@/components/PortfolioHeatmap";
import PnLChart from "@/components/PnLChart";
import PositionsTable from "@/components/PositionsTable";
import TradeBar from "@/components/TradeBar";
import ChatPanel from "@/components/ChatPanel";

export default function Home() {
  const { prices, connectionStatus } = useSSE();
  const [portfolio, setPortfolio] = useState<Portfolio>({
    cash_balance: 10000,
    total_value: 10000,
    positions: [],
  });
  const [watchlist, setWatchlist] = useState<WatchlistItem[]>([]);
  const [selectedTicker, setSelectedTicker] = useState<string | null>(null);
  const [chatOpen, setChatOpen] = useState(true);

  const loadPortfolio = useCallback(async () => {
    try {
      const data = await fetchPortfolio();
      setPortfolio(data);
    } catch {
      // ignore — backend may not be ready
    }
  }, []);

  const loadWatchlist = useCallback(async () => {
    try {
      const data = await fetchWatchlist();
      setWatchlist(data);
      if (!selectedTicker && data.length > 0) {
        setSelectedTicker(data[0].ticker);
      }
    } catch {
      // ignore
    }
  }, [selectedTicker]);

  useEffect(() => {
    loadPortfolio();
    loadWatchlist();
  }, [loadPortfolio, loadWatchlist]);

  // Refresh portfolio periodically to update positions with live prices
  useEffect(() => {
    const interval = setInterval(loadPortfolio, 5000);
    return () => clearInterval(interval);
  }, [loadPortfolio]);

  // Compute live total value from positions + cash
  const liveTotalValue =
    portfolio.cash_balance +
    portfolio.positions.reduce(
      (sum, p) => sum + p.quantity * (prices[p.ticker]?.price ?? p.current_price),
      0
    );

  const tickers = watchlist.map((w) => w.ticker);

  const handleRefreshAll = () => {
    loadPortfolio();
    loadWatchlist();
  };

  return (
    <>
      <Head>
        <title>FinAlly — AI Trading Workstation</title>
        <meta name="description" content="AI-powered trading workstation" />
      </Head>
      <div className="h-screen flex flex-col bg-[#0d1117] text-[#e6edf3] overflow-hidden">
        <Header
          totalValue={liveTotalValue}
          cashBalance={portfolio.cash_balance}
          connectionStatus={connectionStatus}
        />
        <div className="flex-1 flex overflow-hidden">
          {/* Main content area */}
          <div className="flex-1 flex flex-col overflow-hidden">
            <div className="flex-1 flex overflow-hidden">
              {/* Left: Watchlist */}
              <div className="w-[340px] min-w-[280px] border-r border-[#30363d] bg-[#161b22] flex flex-col">
                <WatchlistPanel
                  tickers={tickers}
                  prices={prices}
                  selectedTicker={selectedTicker}
                  onSelectTicker={setSelectedTicker}
                  onWatchlistChange={loadWatchlist}
                />
              </div>
              {/* Center: Chart + Portfolio */}
              <div className="flex-1 flex flex-col overflow-hidden">
                {/* Main Chart */}
                <div className="h-[45%] min-h-[200px] border-b border-[#30363d] bg-[#161b22]">
                  <MainChart
                    ticker={selectedTicker}
                    priceState={
                      selectedTicker ? prices[selectedTicker] ?? null : null
                    }
                  />
                </div>
                {/* Bottom row: Heatmap + P&L + Positions */}
                <div className="flex-1 flex overflow-hidden">
                  <div className="w-1/3 border-r border-[#30363d] bg-[#161b22] p-2 flex flex-col">
                    <h3 className="text-[10px] font-semibold text-[#8b949e] uppercase tracking-wider mb-1 px-1">
                      Heatmap
                    </h3>
                    <div className="flex-1">
                      <PortfolioHeatmap positions={portfolio.positions} />
                    </div>
                  </div>
                  <div className="w-1/3 border-r border-[#30363d] bg-[#161b22] p-2 flex flex-col">
                    <h3 className="text-[10px] font-semibold text-[#8b949e] uppercase tracking-wider mb-1 px-1">
                      Portfolio Value
                    </h3>
                    <div className="flex-1">
                      <PnLChart />
                    </div>
                  </div>
                  <div className="w-1/3 bg-[#161b22] flex flex-col">
                    <h3 className="text-[10px] font-semibold text-[#8b949e] uppercase tracking-wider mt-2 mb-1 px-3">
                      Positions
                    </h3>
                    <div className="flex-1 overflow-auto">
                      <PositionsTable positions={portfolio.positions} />
                    </div>
                  </div>
                </div>
              </div>
            </div>
            {/* Trade bar at bottom */}
            <TradeBar onTradeComplete={handleRefreshAll} />
          </div>
          {/* Chat panel */}
          <div
            className={`${
              chatOpen ? "w-[320px] min-w-[280px]" : "w-0"
            } transition-all`}
          >
            <ChatPanel
              collapsed={!chatOpen}
              onToggle={() => setChatOpen(!chatOpen)}
              onActionsExecuted={handleRefreshAll}
            />
          </div>
        </div>
      </div>
    </>
  );
}
