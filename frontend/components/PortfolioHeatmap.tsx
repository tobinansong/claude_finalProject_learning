import { Treemap, ResponsiveContainer } from "recharts";
import type { Position } from "@/types";

interface PortfolioHeatmapProps {
  positions: Position[];
}

function getColor(pnlPercent: number): string {
  if (pnlPercent > 5) return "#238636";
  if (pnlPercent > 2) return "#2ea043";
  if (pnlPercent > 0) return "#3fb950";
  if (pnlPercent > -2) return "#f85149";
  if (pnlPercent > -5) return "#da3633";
  return "#b62324";
}

interface TreemapContentProps {
  x?: number;
  y?: number;
  width?: number;
  height?: number;
  ticker?: string;
  pnl_percent?: number;
}

function CustomContent({ x = 0, y = 0, width = 0, height = 0, ticker, pnl_percent }: TreemapContentProps) {
  if (width < 30 || height < 20) return null;
  const color = getColor(pnl_percent ?? 0);
  return (
    <g>
      <rect
        x={x}
        y={y}
        width={width}
        height={height}
        fill={color}
        stroke="#0d1117"
        strokeWidth={2}
        rx={3}
      />
      {width > 45 && height > 30 && (
        <>
          <text
            x={x + width / 2}
            y={y + height / 2 - 6}
            textAnchor="middle"
            fill="#e6edf3"
            fontSize={11}
            fontWeight="bold"
            fontFamily="monospace"
          >
            {ticker}
          </text>
          <text
            x={x + width / 2}
            y={y + height / 2 + 10}
            textAnchor="middle"
            fill="#e6edf3"
            fontSize={9}
            fontFamily="monospace"
          >
            {(pnl_percent ?? 0) > 0 ? "+" : ""}
            {(pnl_percent ?? 0).toFixed(1)}%
          </text>
        </>
      )}
    </g>
  );
}

export default function PortfolioHeatmap({ positions }: PortfolioHeatmapProps) {
  if (positions.length === 0) {
    return (
      <div className="flex items-center justify-center h-full text-[#8b949e] text-xs">
        No positions yet
      </div>
    );
  }

  const data = positions.map((p) => ({
    name: p.ticker,
    ticker: p.ticker,
    size: Math.abs(p.quantity * p.current_price),
    pnl_percent: p.pnl_percent,
  }));

  return (
    <div className="h-full w-full">
      <ResponsiveContainer width="100%" height="100%">
        <Treemap
          data={data}
          dataKey="size"
          stroke="#0d1117"
          content={<CustomContent />}
        />
      </ResponsiveContainer>
    </div>
  );
}
