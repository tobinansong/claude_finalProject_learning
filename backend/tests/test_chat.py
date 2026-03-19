"""Tests for LLM chat integration: schemas, mock mode, error handling, trade validation."""

from __future__ import annotations

import json
import os
import sqlite3
import tempfile
from unittest.mock import patch

import pytest

from app.db.connection import set_db_path
from app.db.init_db import init_db, reset_initialized
from app.llm.mock import call_llm_mock
from app.llm.schemas import ChatResponse, TradeAction, WatchlistChange
from app.market.cache import PriceCache


# ── Fixtures ──────────────────────────────────────────────────────────────────


@pytest.fixture(autouse=True)
def _test_db(tmp_path):
    """Use a temporary database for each test."""
    db_path = str(tmp_path / "test.db")
    set_db_path(db_path)
    reset_initialized()
    init_db(force=True)
    yield
    set_db_path(None)
    reset_initialized()


@pytest.fixture
def cache():
    """Create a PriceCache with seed prices for common tickers."""
    c = PriceCache()
    c.update("AAPL", 190.0)
    c.update("GOOGL", 175.0)
    c.update("MSFT", 420.0)
    c.update("PYPL", 70.0)
    return c


# ── Schema tests ──────────────────────────────────────────────────────────────


class TestSchemas:
    def test_chat_response_minimal(self):
        resp = ChatResponse(message="Hello")
        assert resp.message == "Hello"
        assert resp.trades == []
        assert resp.watchlist_changes == []

    def test_chat_response_with_trades(self):
        resp = ChatResponse(
            message="Buying AAPL",
            trades=[TradeAction(ticker="AAPL", side="buy", quantity=10)],
        )
        assert len(resp.trades) == 1
        assert resp.trades[0].ticker == "AAPL"
        assert resp.trades[0].side == "buy"
        assert resp.trades[0].quantity == 10

    def test_chat_response_with_watchlist_changes(self):
        resp = ChatResponse(
            message="Adding PYPL",
            watchlist_changes=[WatchlistChange(ticker="PYPL", action="add")],
        )
        assert len(resp.watchlist_changes) == 1
        assert resp.watchlist_changes[0].ticker == "PYPL"
        assert resp.watchlist_changes[0].action == "add"

    def test_chat_response_full(self):
        resp = ChatResponse(
            message="Done",
            trades=[
                TradeAction(ticker="AAPL", side="buy", quantity=5),
                TradeAction(ticker="MSFT", side="sell", quantity=3),
            ],
            watchlist_changes=[
                WatchlistChange(ticker="PYPL", action="add"),
                WatchlistChange(ticker="NFLX", action="remove"),
            ],
        )
        assert len(resp.trades) == 2
        assert len(resp.watchlist_changes) == 2

    def test_chat_response_from_json(self):
        raw = json.dumps({
            "message": "Test",
            "trades": [{"ticker": "AAPL", "side": "buy", "quantity": 10}],
            "watchlist_changes": [{"ticker": "PYPL", "action": "add"}],
        })
        resp = ChatResponse.model_validate_json(raw)
        assert resp.message == "Test"
        assert resp.trades[0].ticker == "AAPL"

    def test_chat_response_invalid_side(self):
        with pytest.raises(Exception):
            TradeAction(ticker="AAPL", side="hold", quantity=10)

    def test_chat_response_invalid_action(self):
        with pytest.raises(Exception):
            WatchlistChange(ticker="PYPL", action="watch")


# ── Mock LLM tests ───────────────────────────────────────────────────────────


class TestMockLlm:
    def test_buy_keyword(self):
        messages = [{"role": "user", "content": "buy some AAPL stock"}]
        resp = call_llm_mock(messages)
        assert isinstance(resp, ChatResponse)
        assert len(resp.trades) == 1
        assert resp.trades[0].side == "buy"
        assert resp.trades[0].ticker == "AAPL"
        assert resp.trades[0].quantity == 5

    def test_sell_keyword(self):
        messages = [{"role": "user", "content": "sell my AAPL shares"}]
        resp = call_llm_mock(messages)
        assert len(resp.trades) == 1
        assert resp.trades[0].side == "sell"

    def test_add_keyword(self):
        messages = [{"role": "user", "content": "add PYPL to watchlist"}]
        resp = call_llm_mock(messages)
        assert len(resp.watchlist_changes) == 1
        assert resp.watchlist_changes[0].action == "add"
        assert resp.watchlist_changes[0].ticker == "PYPL"

    def test_remove_keyword(self):
        messages = [{"role": "user", "content": "remove PYPL from watchlist"}]
        resp = call_llm_mock(messages)
        assert len(resp.watchlist_changes) == 1
        assert resp.watchlist_changes[0].action == "remove"

    def test_generic_message(self):
        messages = [{"role": "user", "content": "how is my portfolio doing?"}]
        resp = call_llm_mock(messages)
        assert resp.trades == []
        assert resp.watchlist_changes == []
        assert len(resp.message) > 0

    def test_uses_last_user_message(self):
        messages = [
            {"role": "user", "content": "buy something"},
            {"role": "assistant", "content": "OK"},
            {"role": "user", "content": "how is my portfolio?"},
        ]
        resp = call_llm_mock(messages)
        # Should respond to the last user message (no "buy" keyword)
        assert resp.trades == []


# ── Chat endpoint integration tests ──────────────────────────────────────────


class TestChatEndpoint:
    @pytest.fixture
    def app_client(self, cache):
        """Create a test client with mock mode enabled."""
        from fastapi.testclient import TestClient

        # Import here to avoid circular issues
        from app.api import chat as chat_module

        # Wire up the price cache
        chat_module.price_cache = cache

        # Build a minimal FastAPI app
        from fastapi import FastAPI

        app = FastAPI()
        app.include_router(chat_module.router)

        with patch.dict(os.environ, {"LLM_MOCK": "true"}):
            yield TestClient(app)

        chat_module.price_cache = None

    def test_chat_generic_message(self, app_client):
        resp = app_client.post("/api/chat", json={"message": "how is my portfolio?"})
        assert resp.status_code == 200
        data = resp.json()
        assert "message" in data
        assert data["trades_executed"] == []
        assert data["watchlist_changes"] == []
        assert data["errors"] == []

    def test_chat_buy_trade(self, app_client):
        resp = app_client.post("/api/chat", json={"message": "buy some AAPL"})
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["trades_executed"]) == 1
        trade = data["trades_executed"][0]
        assert trade["ticker"] == "AAPL"
        assert trade["side"] == "buy"
        assert trade["quantity"] == 5
        assert trade["price"] == 190.0

    def test_chat_sell_without_position(self, app_client):
        resp = app_client.post("/api/chat", json={"message": "sell my shares"})
        assert resp.status_code == 200
        data = resp.json()
        # Should have an error because we don't own any AAPL
        assert len(data["errors"]) > 0
        assert data["trades_executed"] == []

    def test_chat_add_watchlist(self, app_client):
        resp = app_client.post("/api/chat", json={"message": "add PYPL to watchlist"})
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["watchlist_changes"]) == 1
        assert data["watchlist_changes"][0]["ticker"] == "PYPL"
        assert data["watchlist_changes"][0]["action"] == "add"

    def test_chat_empty_message(self, app_client):
        resp = app_client.post("/api/chat", json={"message": "   "})
        assert resp.status_code == 400

    def test_chat_stores_messages(self, app_client):
        from app.db.connection import get_connection

        app_client.post("/api/chat", json={"message": "hello"})
        conn = get_connection()
        rows = conn.execute(
            "SELECT role, content FROM chat_messages WHERE user_id = 'default' ORDER BY created_at"
        ).fetchall()
        # Should have user message + assistant response
        assert len(rows) >= 2
        assert rows[-2]["role"] == "user"
        assert rows[-1]["role"] == "assistant"

    def test_chat_llm_error_handled(self, app_client):
        """LLM errors should return a graceful error response, not a 500."""
        with patch.dict(os.environ, {"LLM_MOCK": "false"}):
            with patch("app.api.chat.call_llm", side_effect=ValueError("API key missing")):
                resp = app_client.post("/api/chat", json={"message": "test"})
                assert resp.status_code == 200
                data = resp.json()
                assert "error" in data["message"].lower() or len(data["errors"]) > 0


# ── Error handling tests ─────────────────────────────────────────────────────


class TestErrorHandling:
    def test_malformed_json_parsing(self):
        """ChatResponse should reject invalid JSON."""
        with pytest.raises(Exception):
            ChatResponse.model_validate_json("not json at all")

    def test_missing_message_field(self):
        """ChatResponse requires the message field."""
        with pytest.raises(Exception):
            ChatResponse.model_validate_json('{"trades": []}')

    def test_partial_trade_data(self):
        """TradeAction requires all fields."""
        with pytest.raises(Exception):
            TradeAction.model_validate({"ticker": "AAPL"})

    def test_negative_quantity_accepted(self):
        """Schema doesn't validate quantity sign — that's the trade engine's job."""
        trade = TradeAction(ticker="AAPL", side="buy", quantity=-5)
        assert trade.quantity == -5
