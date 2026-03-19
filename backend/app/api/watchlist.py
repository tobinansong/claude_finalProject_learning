"""Watchlist CRUD endpoints."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.db.connection import get_connection
from app.market.cache import PriceCache

router = APIRouter(prefix="/api", tags=["watchlist"])

# Will be set by main.py during app startup
price_cache: PriceCache | None = None
market_source = None


class AddTickerRequest(BaseModel):
    ticker: str


def _get_cache() -> PriceCache:
    assert price_cache is not None, "price_cache not initialized"
    return price_cache


@router.get("/watchlist")
async def get_watchlist():
    """Return current watchlist tickers with latest prices from cache."""
    conn = get_connection()
    rows = conn.execute(
        "SELECT ticker, added_at FROM watchlist WHERE user_id = 'default' ORDER BY added_at",
    ).fetchall()

    cache = _get_cache()
    result = []
    for row in rows:
        ticker = row["ticker"]
        update = cache.get(ticker)
        entry = {
            "ticker": ticker,
            "added_at": row["added_at"],
            "price": update.price if update else None,
            "previous_price": update.previous_price if update else None,
            "change": update.change if update else None,
            "change_percent": update.change_percent if update else None,
            "direction": update.direction if update else None,
        }
        result.append(entry)
    return result


@router.post("/watchlist", status_code=201)
async def add_ticker(body: AddTickerRequest):
    """Add a ticker to the watchlist."""
    ticker = body.ticker.upper().strip()
    if not ticker:
        raise HTTPException(status_code=400, detail="Ticker cannot be empty")

    conn = get_connection()
    existing = conn.execute(
        "SELECT id FROM watchlist WHERE user_id = 'default' AND ticker = ?",
        (ticker,),
    ).fetchone()
    if existing:
        raise HTTPException(status_code=409, detail=f"Ticker {ticker} already in watchlist")

    now = datetime.now(timezone.utc).isoformat()
    row_id = str(uuid.uuid4())
    conn.execute(
        "INSERT INTO watchlist (id, user_id, ticker, added_at) VALUES (?, 'default', ?, ?)",
        (row_id, ticker, now),
    )
    conn.commit()

    # Add ticker to market data source so it starts generating prices
    if market_source is not None:
        await market_source.add_ticker(ticker)

    return {"ticker": ticker, "added_at": now}


@router.delete("/watchlist/{ticker}")
async def remove_ticker(ticker: str):
    """Remove a ticker from the watchlist."""
    ticker = ticker.upper().strip()
    conn = get_connection()
    cursor = conn.execute(
        "DELETE FROM watchlist WHERE user_id = 'default' AND ticker = ?",
        (ticker,),
    )
    conn.commit()

    if cursor.rowcount == 0:
        raise HTTPException(status_code=404, detail=f"Ticker {ticker} not in watchlist")

    # Remove from market data source
    if market_source is not None:
        await market_source.remove_ticker(ticker)

    return {"ticker": ticker, "removed": True}
