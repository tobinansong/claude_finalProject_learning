"""FastAPI application entry point for FinAlly."""

from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api import chat, health, portfolio, watchlist
from app.db import init_db
from app.db.connection import get_connection
from app.market import PriceCache, create_market_data_source, create_stream_router
from app.tasks.snapshot import snapshot_loop

logger = logging.getLogger(__name__)

# Shared state
price_cache = PriceCache()
market_source = None
_snapshot_task: asyncio.Task | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown lifecycle."""
    global market_source, _snapshot_task

    # Initialize database
    init_db()
    logger.info("Database initialized")

    # Load watchlist tickers from DB
    conn = get_connection()
    rows = conn.execute(
        "SELECT ticker FROM watchlist WHERE user_id = 'default'"
    ).fetchall()
    tickers = [row["ticker"] for row in rows]

    # Start market data source
    market_source = create_market_data_source(price_cache)
    await market_source.start(tickers)
    logger.info("Market data source started with tickers: %s", tickers)

    # Wire up shared state to route modules
    watchlist.price_cache = price_cache
    watchlist.market_source = market_source
    portfolio.price_cache = price_cache
    chat.price_cache = price_cache
    chat.market_source = market_source

    # Start portfolio snapshot background task
    _snapshot_task = asyncio.create_task(
        snapshot_loop(portfolio.take_portfolio_snapshot)
    )

    yield

    # Shutdown
    if _snapshot_task is not None:
        _snapshot_task.cancel()
        try:
            await _snapshot_task
        except asyncio.CancelledError:
            pass

    if market_source is not None:
        await market_source.stop()
        logger.info("Market data source stopped")


app = FastAPI(title="FinAlly", version="0.1.0", lifespan=lifespan)

# Include API routers
app.include_router(health.router)
app.include_router(watchlist.router)
app.include_router(portfolio.router)
app.include_router(chat.router)

# SSE streaming router (uses factory pattern from market module)
stream_router = create_stream_router(price_cache)
app.include_router(stream_router)

# Mount static files for Next.js export (must be last — catch-all)
_static_dir = Path("/app/static")
if _static_dir.is_dir():
    app.mount("/", StaticFiles(directory=str(_static_dir), html=True), name="static")
