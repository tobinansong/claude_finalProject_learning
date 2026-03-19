import { useEffect, useRef } from "react";
import type { PriceState } from "@/types";

interface MainChartProps {
  ticker: string | null;
  priceState: PriceState | null;
}

export default function MainChart({ ticker, priceState }: MainChartProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas || !priceState || priceState.history.length < 2) return;

    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const dpr = window.devicePixelRatio || 1;
    const rect = canvas.getBoundingClientRect();
    canvas.width = rect.width * dpr;
    canvas.height = rect.height * dpr;
    ctx.scale(dpr, dpr);

    const w = rect.width;
    const h = rect.height;
    const padding = { top: 20, right: 60, bottom: 30, left: 10 };
    const chartW = w - padding.left - padding.right;
    const chartH = h - padding.top - padding.bottom;

    const data = priceState.history;
    const prices = data.map((d) => d.price);
    const min = Math.min(...prices);
    const max = Math.max(...prices);
    const range = max - min || 1;

    // Clear
    ctx.clearRect(0, 0, w, h);

    // Grid lines
    ctx.strokeStyle = "#30363d";
    ctx.lineWidth = 0.5;
    const gridLines = 5;
    for (let i = 0; i <= gridLines; i++) {
      const y = padding.top + (i / gridLines) * chartH;
      ctx.beginPath();
      ctx.moveTo(padding.left, y);
      ctx.lineTo(w - padding.right, y);
      ctx.stroke();

      // Price labels
      const price = max - (i / gridLines) * range;
      ctx.fillStyle = "#8b949e";
      ctx.font = "10px monospace";
      ctx.textAlign = "left";
      ctx.fillText(price.toFixed(2), w - padding.right + 5, y + 3);
    }

    // Price line
    const isUp = prices[prices.length - 1] >= prices[0];
    const lineColor = isUp ? "#3fb950" : "#f85149";

    ctx.beginPath();
    ctx.strokeStyle = lineColor;
    ctx.lineWidth = 1.5;
    ctx.lineJoin = "round";

    data.forEach((d, i) => {
      const x = padding.left + (i / (data.length - 1)) * chartW;
      const y = padding.top + chartH - ((d.price - min) / range) * chartH;
      if (i === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    });
    ctx.stroke();

    // Gradient fill
    const gradient = ctx.createLinearGradient(0, padding.top, 0, h - padding.bottom);
    gradient.addColorStop(0, isUp ? "rgba(63,185,80,0.15)" : "rgba(248,81,73,0.15)");
    gradient.addColorStop(1, "rgba(0,0,0,0)");

    ctx.lineTo(
      padding.left + chartW,
      padding.top + chartH
    );
    ctx.lineTo(padding.left, padding.top + chartH);
    ctx.closePath();
    ctx.fillStyle = gradient;
    ctx.fill();

    // Current price line
    const lastPrice = prices[prices.length - 1];
    const lastY = padding.top + chartH - ((lastPrice - min) / range) * chartH;
    ctx.setLineDash([4, 4]);
    ctx.strokeStyle = lineColor;
    ctx.lineWidth = 0.8;
    ctx.beginPath();
    ctx.moveTo(padding.left, lastY);
    ctx.lineTo(w - padding.right, lastY);
    ctx.stroke();
    ctx.setLineDash([]);
  }, [priceState]);

  if (!ticker) {
    return (
      <div className="flex items-center justify-center h-full text-[#8b949e] text-sm">
        Select a ticker to view chart
      </div>
    );
  }

  const price = priceState?.price ?? 0;
  const direction = priceState?.direction ?? "unchanged";

  return (
    <div className="flex flex-col h-full">
      <div className="flex items-center gap-3 px-3 py-2 border-b border-[#30363d]">
        <span className="font-bold text-[#ecad0a]">{ticker}</span>
        <span
          className={`text-sm font-semibold tabular-nums ${
            direction === "up"
              ? "text-[#3fb950]"
              : direction === "down"
              ? "text-[#f85149]"
              : ""
          }`}
        >
          ${price.toFixed(2)}
        </span>
      </div>
      <div className="flex-1 p-2">
        <canvas
          ref={canvasRef}
          className="w-full h-full"
          style={{ display: "block" }}
        />
      </div>
    </div>
  );
}
