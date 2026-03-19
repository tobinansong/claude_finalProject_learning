import type { ConnectionStatus } from "@/types";

interface HeaderProps {
  totalValue: number;
  cashBalance: number;
  connectionStatus: ConnectionStatus;
}

const statusColors: Record<ConnectionStatus, string> = {
  connected: "bg-[#3fb950]",
  reconnecting: "bg-[#ecad0a]",
  disconnected: "bg-[#f85149]",
};

function formatCurrency(value: number): string {
  return value.toLocaleString("en-US", {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: 2,
  });
}

export default function Header({
  totalValue,
  cashBalance,
  connectionStatus,
}: HeaderProps) {
  return (
    <header className="flex items-center justify-between px-4 py-2 bg-[#161b22] border-b border-[#30363d]">
      <div className="flex items-center gap-3">
        <h1 className="text-lg font-bold text-[#ecad0a] tracking-wider">
          FinAlly
        </h1>
        <div className="flex items-center gap-1.5">
          <span
            className={`w-2 h-2 rounded-full ${statusColors[connectionStatus]}`}
            title={connectionStatus}
          />
          <span className="text-xs text-[#8b949e] capitalize">
            {connectionStatus}
          </span>
        </div>
      </div>
      <div className="flex items-center gap-6">
        <div>
          <span className="text-xs text-[#8b949e] mr-2">Portfolio</span>
          <span className="text-sm font-semibold">
            {formatCurrency(totalValue)}
          </span>
        </div>
        <div>
          <span className="text-xs text-[#8b949e] mr-2">Cash</span>
          <span className="text-sm font-semibold">
            {formatCurrency(cashBalance)}
          </span>
        </div>
      </div>
    </header>
  );
}
