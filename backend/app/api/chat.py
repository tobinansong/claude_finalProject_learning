"""Chat endpoint: LLM-powered AI trading assistant."""

from __future__ import annotations

import json
import os
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.db.connection import get_connection
from app.llm.client import call_llm
from app.llm.mock import call_llm_mock
from app.llm.schemas import ChatResponse
from app.market.cache import PriceCache

router = APIRouter(prefix="/api", tags=["chat"])

# Will be set by main.py during app startup
price_cache: PriceCache | None = None
market_source = None

SYSTEM_PROMPT = """You are FinAlly, an AI trading assistant. You help users analyze their portfolio and execute trades. Be concise and data-driven. Always respond with the requested JSON format.

You can:
- Analyze portfolio composition, risk concentration, and P&L
- Suggest and execute trades when the user asks or agrees
- Manage the watchlist (add/remove tickers)

When executing trades, specify them in the trades array. When managing the watchlist, specify changes in the watchlist_changes array. If no action is needed, leave those arrays empty.

Always respond with valid JSON matching this schema:
{
  "message": "Your conversational response",
  "trades": [{"ticker": "AAPL", "side": "buy", "quantity": 10}],
  "watchlist_changes": [{"ticker": "PYPL", "action": "add"}]
}"""


class ChatRequest(BaseModel):
    message: str


def _get_cache() -> PriceCache:
    assert price_cache is not None, "price_cache not initialized"
    return price_cache


def _build_portfolio_context() -> str:
    """Build a text summary of the user's current portfolio state."""
    conn = get_connection()
    cache = _get_cache()

    # Cash balance
    user = conn.execute(
        "SELECT cash_balance FROM users_profile WHERE id = 'default'"
    ).fetchone()
    cash = user["cash_balance"] if user else 10000.0

    # Positions with current prices
    rows = conn.execute(
        "SELECT ticker, quantity, avg_cost FROM positions WHERE user_id = 'default'"
    ).fetchall()

    positions_text = []
    total_positions_value = 0.0
    for row in rows:
        ticker = row["ticker"]
        qty = row["quantity"]
        avg_cost = row["avg_cost"]
        current_price = cache.get_price(ticker) or avg_cost
        market_value = qty * current_price
        unrealized_pnl = market_value - (qty * avg_cost)
        total_positions_value += market_value
        positions_text.append(
            f"  {ticker}: {qty} shares @ avg ${avg_cost:.2f}, "
            f"current ${current_price:.2f}, "
            f"value ${market_value:.2f}, P&L ${unrealized_pnl:+.2f}"
        )

    # Watchlist with prices
    watchlist_rows = conn.execute(
        "SELECT ticker FROM watchlist WHERE user_id = 'default' ORDER BY added_at"
    ).fetchall()
    watchlist_text = []
    for row in watchlist_rows:
        ticker = row["ticker"]
        price = cache.get_price(ticker)
        price_str = f"${price:.2f}" if price else "no data"
        watchlist_text.append(f"  {ticker}: {price_str}")

    total_value = cash + total_positions_value

    context = f"""Current Portfolio State:
- Cash: ${cash:.2f}
- Total Portfolio Value: ${total_value:.2f}
- Positions ({len(rows)}):
{chr(10).join(positions_text) if positions_text else "  (none)"}
- Watchlist ({len(watchlist_rows)}):
{chr(10).join(watchlist_text) if watchlist_text else "  (none)"}"""

    return context


def _load_chat_history(limit: int = 20) -> list[dict]:
    """Load recent chat messages from the database."""
    conn = get_connection()
    rows = conn.execute(
        "SELECT role, content FROM chat_messages WHERE user_id = 'default' "
        "ORDER BY created_at DESC LIMIT ?",
        (limit,),
    ).fetchall()

    # Reverse to get chronological order
    messages = []
    for row in reversed(rows):
        messages.append({"role": row["role"], "content": row["content"]})
    return messages


def _execute_trade(ticker: str, side: str, quantity: float) -> dict:
    """Execute a trade using the same logic as the portfolio trade endpoint."""
    conn = get_connection()
    cache = _get_cache()

    ticker = ticker.upper().strip()
    current_price = cache.get_price(ticker)
    if current_price is None:
        return {"error": f"No price available for {ticker}"}

    user = conn.execute(
        "SELECT cash_balance FROM users_profile WHERE id = 'default'"
    ).fetchone()
    if user is None:
        return {"error": "Default user not found"}

    cash = user["cash_balance"]
    now = datetime.now(timezone.utc).isoformat()
    trade_id = str(uuid.uuid4())

    if side == "buy":
        total_cost = current_price * quantity
        if total_cost > cash:
            return {
                "error": f"Insufficient cash for {ticker}. Need ${total_cost:.2f}, have ${cash:.2f}"
            }

        conn.execute(
            "UPDATE users_profile SET cash_balance = cash_balance - ? WHERE id = 'default'",
            (total_cost,),
        )

        existing = conn.execute(
            "SELECT quantity, avg_cost FROM positions WHERE user_id = 'default' AND ticker = ?",
            (ticker,),
        ).fetchone()

        if existing:
            old_qty = existing["quantity"]
            old_cost = existing["avg_cost"]
            new_qty = old_qty + quantity
            new_avg_cost = (old_qty * old_cost + quantity * current_price) / new_qty
            conn.execute(
                "UPDATE positions SET quantity = ?, avg_cost = ?, updated_at = ? "
                "WHERE user_id = 'default' AND ticker = ?",
                (new_qty, new_avg_cost, now, ticker),
            )
        else:
            conn.execute(
                "INSERT INTO positions (id, user_id, ticker, quantity, avg_cost, updated_at) "
                "VALUES (?, 'default', ?, ?, ?, ?)",
                (str(uuid.uuid4()), ticker, quantity, current_price, now),
            )

    elif side == "sell":
        existing = conn.execute(
            "SELECT quantity, avg_cost FROM positions WHERE user_id = 'default' AND ticker = ?",
            (ticker,),
        ).fetchone()

        if existing is None or existing["quantity"] < quantity:
            available = existing["quantity"] if existing else 0
            return {
                "error": f"Insufficient shares of {ticker}. Have {available}, trying to sell {quantity}"
            }

        total_proceeds = current_price * quantity
        conn.execute(
            "UPDATE users_profile SET cash_balance = cash_balance + ? WHERE id = 'default'",
            (total_proceeds,),
        )

        new_qty = existing["quantity"] - quantity
        if new_qty < 1e-9:
            conn.execute(
                "DELETE FROM positions WHERE user_id = 'default' AND ticker = ?",
                (ticker,),
            )
        else:
            conn.execute(
                "UPDATE positions SET quantity = ?, updated_at = ? "
                "WHERE user_id = 'default' AND ticker = ?",
                (new_qty, now, ticker),
            )

    # Record trade
    conn.execute(
        "INSERT INTO trades (id, user_id, ticker, side, quantity, price, executed_at) "
        "VALUES (?, 'default', ?, ?, ?, ?, ?)",
        (trade_id, ticker, side, quantity, current_price, now),
    )
    conn.commit()

    return {
        "trade_id": trade_id,
        "ticker": ticker,
        "side": side,
        "quantity": quantity,
        "price": round(current_price, 2),
        "total": round(current_price * quantity, 2),
    }


def _execute_watchlist_change(ticker: str, action: str) -> dict:
    """Add or remove a ticker from the watchlist."""
    conn = get_connection()
    ticker = ticker.upper().strip()
    now = datetime.now(timezone.utc).isoformat()

    if action == "add":
        existing = conn.execute(
            "SELECT id FROM watchlist WHERE user_id = 'default' AND ticker = ?",
            (ticker,),
        ).fetchone()
        if existing:
            return {"ticker": ticker, "action": "add", "note": "already in watchlist"}

        conn.execute(
            "INSERT INTO watchlist (id, user_id, ticker, added_at) VALUES (?, 'default', ?, ?)",
            (str(uuid.uuid4()), ticker, now),
        )
        conn.commit()
        return {"ticker": ticker, "action": "add"}

    elif action == "remove":
        cursor = conn.execute(
            "DELETE FROM watchlist WHERE user_id = 'default' AND ticker = ?",
            (ticker,),
        )
        conn.commit()
        if cursor.rowcount == 0:
            return {"ticker": ticker, "action": "remove", "note": "was not in watchlist"}
        return {"ticker": ticker, "action": "remove"}

    return {"error": f"Unknown action: {action}"}


def _store_message(role: str, content: str, actions: dict | None = None) -> None:
    """Store a chat message in the database."""
    conn = get_connection()
    now = datetime.now(timezone.utc).isoformat()
    actions_json = json.dumps(actions) if actions else None
    conn.execute(
        "INSERT INTO chat_messages (id, user_id, role, content, actions, created_at) "
        "VALUES (?, 'default', ?, ?, ?, ?)",
        (str(uuid.uuid4()), role, content, actions_json, now),
    )
    conn.commit()


@router.post("/chat")
async def chat(body: ChatRequest):
    """Send a message to the AI assistant and receive a response with optional actions."""
    if not body.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")

    # Store user message
    _store_message("user", body.message)

    # Build context and messages
    portfolio_context = _build_portfolio_context()
    chat_history = _load_chat_history(limit=20)

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT + "\n\n" + portfolio_context},
        *chat_history,
        {"role": "user", "content": body.message},
    ]

    # Call LLM (mock or real)
    use_mock = os.environ.get("LLM_MOCK", "false").lower() == "true"
    try:
        if use_mock:
            llm_response: ChatResponse = call_llm_mock(messages)
        else:
            llm_response = call_llm(messages)
    except Exception as e:
        error_msg = f"I'm having trouble processing your request right now. Error: {str(e)}"
        _store_message("assistant", error_msg)
        return {
            "message": error_msg,
            "trades_executed": [],
            "watchlist_changes": [],
            "errors": [str(e)],
        }

    # Auto-execute trades
    trades_executed = []
    errors = []
    for trade in llm_response.trades:
        result = _execute_trade(trade.ticker, trade.side, trade.quantity)
        if "error" in result:
            errors.append(result["error"])
        else:
            trades_executed.append(result)

    # Auto-execute watchlist changes
    watchlist_changes = []
    for change in llm_response.watchlist_changes:
        result = _execute_watchlist_change(change.ticker, change.action)
        if "error" in result:
            errors.append(result["error"])
        else:
            watchlist_changes.append(result)

    # Store assistant response with actions
    actions = {
        "trades_executed": trades_executed,
        "watchlist_changes": watchlist_changes,
        "errors": errors,
    }
    _store_message("assistant", llm_response.message, actions)

    return {
        "message": llm_response.message,
        "trades_executed": trades_executed,
        "watchlist_changes": watchlist_changes,
        "errors": errors,
    }
