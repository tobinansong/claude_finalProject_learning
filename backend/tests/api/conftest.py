"""Shared fixtures for API tests."""

import os
import tempfile

import pytest
from httpx import ASGITransport, AsyncClient

from app.db.connection import set_db_path
from app.db.init_db import init_db, reset_initialized
from app.market.cache import PriceCache


@pytest.fixture
def price_cache():
    """Fresh PriceCache instance with seed prices."""
    cache = PriceCache()
    cache.update("AAPL", 190.50)
    cache.update("GOOGL", 175.00)
    cache.update("MSFT", 420.00)
    cache.update("AMZN", 185.00)
    cache.update("TSLA", 250.00)
    cache.update("NVDA", 800.00)
    cache.update("META", 500.00)
    cache.update("JPM", 195.00)
    cache.update("V", 280.00)
    cache.update("NFLX", 600.00)
    return cache


@pytest.fixture
def temp_db():
    """Create a temporary database file for testing."""
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    set_db_path(path)
    reset_initialized()
    init_db(force=True)
    yield path
    set_db_path(None)
    reset_initialized()
    try:
        os.unlink(path)
    except OSError:
        pass


@pytest.fixture
async def client(temp_db, price_cache):
    """AsyncClient wired to the FastAPI app with test DB and price cache."""
    from app.api import chat, portfolio, watchlist
    from app.api.health import router as health_router
    from app.api.chat import router as chat_router

    # Wire price cache into modules
    watchlist.price_cache = price_cache
    watchlist.market_source = None  # no real market source in tests
    portfolio.price_cache = price_cache
    chat.price_cache = price_cache
    chat.market_source = None

    # Use mock LLM for tests
    os.environ["LLM_MOCK"] = "true"

    # Build a minimal app (no lifespan — we manage DB ourselves)
    from fastapi import FastAPI

    app = FastAPI()
    app.include_router(health_router)
    app.include_router(watchlist.router)
    app.include_router(portfolio.router)
    app.include_router(chat_router)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
