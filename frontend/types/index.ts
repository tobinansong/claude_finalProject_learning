export interface PriceUpdate {
  ticker: string;
  price: number;
  prev_price: number;
  timestamp: string;
  direction: "up" | "down" | "unchanged";
}

export interface PriceState {
  price: number;
  prevPrice: number;
  direction: "up" | "down" | "unchanged";
  timestamp: string;
  history: { time: number; price: number }[];
}

export type PriceMap = Record<string, PriceState>;

export type ConnectionStatus = "connected" | "reconnecting" | "disconnected";

export interface WatchlistItem {
  id: string;
  ticker: string;
  added_at: string;
}

export interface Position {
  ticker: string;
  quantity: number;
  avg_cost: number;
  current_price: number;
  unrealized_pnl: number;
  pnl_percent: number;
}

export interface Portfolio {
  cash_balance: number;
  total_value: number;
  positions: Position[];
}

export interface PortfolioSnapshot {
  total_value: number;
  recorded_at: string;
}

export interface TradeRequest {
  ticker: string;
  quantity: number;
  side: "buy" | "sell";
}

export interface TradeResponse {
  id: string;
  ticker: string;
  side: "buy" | "sell";
  quantity: number;
  price: number;
  executed_at: string;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  actions?: ChatActions | null;
  created_at: string;
}

export interface ChatActions {
  trades?: { ticker: string; side: string; quantity: number; price?: number }[];
  watchlist_changes?: { ticker: string; action: string }[];
}

export interface ChatResponse {
  message: string;
  trades?: { ticker: string; side: string; quantity: number; price?: number; error?: string }[];
  trades_executed?: { ticker: string; side: string; quantity: number; price?: number; error?: string }[];
  watchlist_changes?: { ticker: string; action: string }[];
}
