import { useEffect, useState, useCallback } from "react";
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  ResponsiveContainer,
  Tooltip,
} from "recharts";
import { fetchPortfolioHistory } from "@/lib/api";
import type { PortfolioSnapshot } from "@/types";

export default function PnLChart() {
  const [data, setData] = useState<PortfolioSnapshot[]>([]);

  const loadHistory = useCallback(async () => {
    try {
      const history = await fetchPortfolioHistory();
      setData(history);
    } catch {
      // ignore
    }
  }, []);

  useEffect(() => {
    loadHistory();
    const interval = setInterval(loadHistory, 30000);
    return () => clearInterval(interval);
  }, [loadHistory]);

  if (data.length === 0) {
    return (
      <div className="flex items-center justify-center h-full text-[#8b949e] text-xs">
        Waiting for portfolio data...
      </div>
    );
  }

  const values = data.map((d) => d.total_value);
  const min = Math.min(...values);
  const max = Math.max(...values);
  const isUp = values[values.length - 1] >= values[0];

  const chartData = data.map((d) => ({
    time: new Date(d.recorded_at).toLocaleTimeString([], {
      hour: "2-digit",
      minute: "2-digit",
    }),
    value: d.total_value,
  }));

  return (
    <div className="h-full w-full">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={chartData} margin={{ top: 5, right: 5, bottom: 5, left: 5 }}>
          <XAxis
            dataKey="time"
            tick={{ fontSize: 9, fill: "#8b949e" }}
            axisLine={{ stroke: "#30363d" }}
            tickLine={false}
          />
          <YAxis
            domain={[min * 0.999, max * 1.001]}
            tick={{ fontSize: 9, fill: "#8b949e" }}
            axisLine={{ stroke: "#30363d" }}
            tickLine={false}
            tickFormatter={(v: number) => `$${v.toFixed(0)}`}
            width={55}
          />
          <Tooltip
            contentStyle={{
              background: "#161b22",
              border: "1px solid #30363d",
              borderRadius: 4,
              fontSize: 11,
              color: "#e6edf3",
            }}
            formatter={(value) => [`$${Number(value).toFixed(2)}`, "Value"]}
          />
          <Line
            type="monotone"
            dataKey="value"
            stroke={isUp ? "#3fb950" : "#f85149"}
            strokeWidth={1.5}
            dot={false}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
