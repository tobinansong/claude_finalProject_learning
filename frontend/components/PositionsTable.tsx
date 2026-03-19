import type { Position } from "@/types";

interface PositionsTableProps {
  positions: Position[];
}

export default function PositionsTable({ positions }: PositionsTableProps) {
  if (positions.length === 0) {
    return (
      <div className="flex items-center justify-center h-full text-[#8b949e] text-xs">
        No positions — make a trade to get started
      </div>
    );
  }

  return (
    <div className="overflow-auto h-full">
      <table className="w-full text-xs">
        <thead>
          <tr className="text-[#8b949e] border-b border-[#30363d]">
            <th className="text-left py-1.5 px-3 font-medium">Ticker</th>
            <th className="text-right py-1.5 px-2 font-medium">Qty</th>
            <th className="text-right py-1.5 px-2 font-medium">Avg Cost</th>
            <th className="text-right py-1.5 px-2 font-medium">Price</th>
            <th className="text-right py-1.5 px-2 font-medium">P&L</th>
            <th className="text-right py-1.5 px-2 font-medium">%</th>
          </tr>
        </thead>
        <tbody>
          {positions.map((pos) => (
            <tr
              key={pos.ticker}
              className="border-b border-[#30363d]/50 hover:bg-[#1a1a2e] transition-colors"
            >
              <td className="py-1.5 px-3 font-semibold text-[#ecad0a]">
                {pos.ticker}
              </td>
              <td className="py-1.5 px-2 text-right tabular-nums">
                {pos.quantity}
              </td>
              <td className="py-1.5 px-2 text-right tabular-nums">
                ${pos.avg_cost.toFixed(2)}
              </td>
              <td className="py-1.5 px-2 text-right tabular-nums">
                ${pos.current_price.toFixed(2)}
              </td>
              <td
                className={`py-1.5 px-2 text-right tabular-nums font-medium ${
                  pos.unrealized_pnl >= 0
                    ? "text-[#3fb950]"
                    : "text-[#f85149]"
                }`}
              >
                {pos.unrealized_pnl >= 0 ? "+" : ""}$
                {pos.unrealized_pnl.toFixed(2)}
              </td>
              <td
                className={`py-1.5 px-2 text-right tabular-nums ${
                  pos.pnl_percent >= 0 ? "text-[#3fb950]" : "text-[#f85149]"
                }`}
              >
                {pos.pnl_percent >= 0 ? "+" : ""}
                {pos.pnl_percent.toFixed(2)}%
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
