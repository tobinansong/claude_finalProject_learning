"""Portfolio endpoints: positions, trade execution, history."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, field_validator

from app.db.connection import get_connection
from app.market.cache import PriceCache

router = APIRouter(prefix="/api/portfolio", tags=["portfolio"])

# Will be set by main.py during app startup
price_cache: PriceCache | None = None


class TradeRequest(BaseModel):
    ticker: str
    quantity: float
    side: str

    @field_validator("side")
    @classmethod
    def validate_side(cls, v: str) -> str:
        v = v.lower().strip()
        if v not in ("buy", "sell"):
            raise ValueError("side must be 'buy' or 'sell'")
        return v

    @field_validator("ticker")
    @classmethod
    def validate_ticker(cls, v: str) -> str:
        return v.upper().strip()

    @field_validator("quantity")
    @classmethod
    def validate_quantity(cls, v: float) -> float:
        if v <= 0:
            raise ValueError("quantity must be positive")
        return v


def _get_cache() -> PriceCache:
    assert price_cache is not None, "price_cache not initialized"
    return price_cache


def take_portfolio_snapshot(conn=None) -> None:
    """Record current portfolio total value as a snapshot."""
    if conn is None:
        conn = get_connection()
    cache = _get_cache()

    user = conn.execute(
        "SELECT cash_balance FROM users_profile WHERE id = 'default'"
    ).fetchone()
    if user is None:
        return

    cash = user["cash_balance"]
    positions = conn.execute(
        "SELECT ticker, quantity FROM positions WHERE user_id = 'default'"
    ).fetchall()

    positions_value = 0.0
    for pos in positions:
        price = cache.get_price(pos["ticker"])
        if price is not None:
            positions_value += pos["quantity"] * price

    total_value = cash + positions_value
    now = datetime.now(timezone.utc).isoformat()
    conn.execute(
        "INSERT INTO portfolio_snapshots (id, user_id, total_value, recorded_at) VALUES (?, 'default', ?, ?)",
        (str(uuid.uuid4()), total_value, now),
    )
    conn.commit()


@router.get("")
async def get_portfolio():
    """Return positions with current prices, unrealized P&L, cash, and total value."""
    conn = get_connection()
    cache = _get_cache()

    user = conn.execute(
        "SELECT cash_balance FROM users_profile WHERE id = 'default'"
    ).fetchone()
    if user is None:
        raise HTTPException(status_code=500, detail="Default user not found")

    cash = user["cash_balance"]

    rows = conn.execute(
        "SELECT ticker, quantity, avg_cost, updated_at FROM positions WHERE user_id = 'default'"
    ).fetchall()

    positions = []
    total_positions_value = 0.0
    for row in rows:
        ticker = row["ticker"]
        quantity = row["quantity"]
        avg_cost = row["avg_cost"]
        current_price = cache.get_price(ticker)

        if current_price is None:
            current_price = avg_cost  # fallback if no market data

        market_value = quantity * current_price
        cost_basis = quantity * avg_cost
        unrealized_pnl = market_value - cost_basis
        pnl_percent = (unrealized_pnl / cost_basis * 100) if cost_basis != 0 else 0.0
        total_positions_value += market_value

        positions.append({
            "ticker": ticker,
            "quantity": quantity,
            "avg_cost": round(avg_cost, 2),
            "current_price": round(current_price, 2),
            "market_value": round(market_value, 2),
            "unrealized_pnl": round(unrealized_pnl, 2),
            "pnl_percent": round(pnl_percent, 2),
            "updated_at": row["updated_at"],
        })

    total_value = cash + total_positions_value
    return {
        "cash_balance": round(cash, 2),
        "positions": positions,
        "total_value": round(total_value, 2),
        "total_unrealized_pnl": round(total_positions_value - sum(p["quantity"] * p["avg_cost"] for p in rows), 2) if rows else 0.0,
    }


@router.post("/trade")
async def execute_trade(body: TradeRequest):
    """Execute a market order: buy or sell shares at the current price."""
    conn = get_connection()
    cache = _get_cache()

    current_price = cache.get_price(body.ticker)
    if current_price is None:
        raise HTTPException(status_code=400, detail=f"No price available for {body.ticker}")

    user = conn.execute(
        "SELECT cash_balance FROM users_profile WHERE id = 'default'"
    ).fetchone()
    if user is None:
        raise HTTPException(status_code=500, detail="Default user not found")

    cash = user["cash_balance"]
    now = datetime.now(timezone.utc).isoformat()
    trade_id = str(uuid.uuid4())

    if body.side == "buy":
        total_cost = current_price * body.quantity
        if total_cost > cash:
            raise HTTPException(
                status_code=400,
                detail=f"Insufficient cash. Need ${total_cost:.2f}, have ${cash:.2f}",
            )

        # Deduct cash
        conn.execute(
            "UPDATE users_profile SET cash_balance = cash_balance - ? WHERE id = 'default'",
            (total_cost,),
        )

        # Update or create position
        existing = conn.execute(
            "SELECT quantity, avg_cost FROM positions WHERE user_id = 'default' AND ticker = ?",
            (body.ticker,),
        ).fetchone()

        if existing:
            old_qty = existing["quantity"]
            old_cost = existing["avg_cost"]
            new_qty = old_qty + body.quantity
            new_avg_cost = (old_qty * old_cost + body.quantity * current_price) / new_qty
            conn.execute(
                "UPDATE positions SET quantity = ?, avg_cost = ?, updated_at = ? WHERE user_id = 'default' AND ticker = ?",
                (new_qty, new_avg_cost, now, body.ticker),
            )
        else:
            conn.execute(
                "INSERT INTO positions (id, user_id, ticker, quantity, avg_cost, updated_at) VALUES (?, 'default', ?, ?, ?, ?)",
                (str(uuid.uuid4()), body.ticker, body.quantity, current_price, now),
            )

    elif body.side == "sell":
        existing = conn.execute(
            "SELECT quantity, avg_cost FROM positions WHERE user_id = 'default' AND ticker = ?",
            (body.ticker,),
        ).fetchone()

        if existing is None or existing["quantity"] < body.quantity:
            available = existing["quantity"] if existing else 0
            raise HTTPException(
                status_code=400,
                detail=f"Insufficient shares. Have {available}, trying to sell {body.quantity}",
            )

        total_proceeds = current_price * body.quantity
        conn.execute(
            "UPDATE users_profile SET cash_balance = cash_balance + ? WHERE id = 'default'",
            (total_proceeds,),
        )

        new_qty = existing["quantity"] - body.quantity
        if new_qty < 1e-9:  # effectively zero
            conn.execute(
                "DELETE FROM positions WHERE user_id = 'default' AND ticker = ?",
                (body.ticker,),
            )
        else:
            conn.execute(
                "UPDATE positions SET quantity = ?, updated_at = ? WHERE user_id = 'default' AND ticker = ?",
                (new_qty, now, body.ticker),
            )

    # Record trade
    conn.execute(
        "INSERT INTO trades (id, user_id, ticker, side, quantity, price, executed_at) VALUES (?, 'default', ?, ?, ?, ?, ?)",
        (trade_id, body.ticker, body.side, body.quantity, current_price, now),
    )
    conn.commit()

    # Take a portfolio snapshot after trade
    take_portfolio_snapshot(conn)

    return {
        "trade_id": trade_id,
        "ticker": body.ticker,
        "side": body.side,
        "quantity": body.quantity,
        "price": round(current_price, 2),
        "total": round(current_price * body.quantity, 2),
        "executed_at": now,
    }


@router.get("/history")
async def get_portfolio_history():
    """Return portfolio value snapshots over time."""
    conn = get_connection()
    rows = conn.execute(
        "SELECT total_value, recorded_at FROM portfolio_snapshots WHERE user_id = 'default' ORDER BY recorded_at"
    ).fetchall()
    return [{"total_value": row["total_value"], "recorded_at": row["recorded_at"]} for row in rows]
