"""Tests for database schema creation, seed data, and initialization."""

import sqlite3
import tempfile
import os

import pytest

from app.db.connection import get_connection, set_db_path, close_connection
from app.db.init_db import (
    DEFAULT_CASH_BALANCE,
    DEFAULT_TICKERS,
    DEFAULT_USER_ID,
    init_db,
    reset_initialized,
)
from app.db.schema import CREATE_TABLES


@pytest.fixture(autouse=True)
def isolated_db(tmp_path):
    """Use a fresh temporary database for each test."""
    db_file = str(tmp_path / "test_finally.db")
    set_db_path(db_file)
    reset_initialized()
    yield db_file
    close_connection()
    set_db_path(None)


class TestSchemaCreation:
    def test_all_tables_created(self):
        init_db()
        conn = get_connection()
        tables = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        ).fetchall()
        table_names = sorted(row["name"] for row in tables)
        expected = sorted([
            "chat_messages",
            "portfolio_snapshots",
            "positions",
            "trades",
            "users_profile",
            "watchlist",
        ])
        assert table_names == expected

    def test_users_profile_columns(self):
        init_db()
        conn = get_connection()
        columns = conn.execute("PRAGMA table_info(users_profile)").fetchall()
        col_names = [c["name"] for c in columns]
        assert col_names == ["id", "cash_balance", "created_at"]

    def test_watchlist_columns(self):
        init_db()
        conn = get_connection()
        columns = conn.execute("PRAGMA table_info(watchlist)").fetchall()
        col_names = [c["name"] for c in columns]
        assert col_names == ["id", "user_id", "ticker", "added_at"]

    def test_positions_columns(self):
        init_db()
        conn = get_connection()
        columns = conn.execute("PRAGMA table_info(positions)").fetchall()
        col_names = [c["name"] for c in columns]
        assert col_names == ["id", "user_id", "ticker", "quantity", "avg_cost", "updated_at"]

    def test_trades_columns(self):
        init_db()
        conn = get_connection()
        columns = conn.execute("PRAGMA table_info(trades)").fetchall()
        col_names = [c["name"] for c in columns]
        assert col_names == ["id", "user_id", "ticker", "side", "quantity", "price", "executed_at"]

    def test_trades_side_check_constraint(self):
        init_db()
        conn = get_connection()
        import uuid
        from datetime import datetime, timezone
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO trades (id, user_id, ticker, side, quantity, price, executed_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (str(uuid.uuid4()), "default", "AAPL", "invalid", 10, 150.0,
                 datetime.now(timezone.utc).isoformat()),
            )

    def test_portfolio_snapshots_columns(self):
        init_db()
        conn = get_connection()
        columns = conn.execute("PRAGMA table_info(portfolio_snapshots)").fetchall()
        col_names = [c["name"] for c in columns]
        assert col_names == ["id", "user_id", "total_value", "recorded_at"]

    def test_chat_messages_columns(self):
        init_db()
        conn = get_connection()
        columns = conn.execute("PRAGMA table_info(chat_messages)").fetchall()
        col_names = [c["name"] for c in columns]
        assert col_names == ["id", "user_id", "role", "content", "actions", "created_at"]

    def test_chat_messages_role_check_constraint(self):
        init_db()
        conn = get_connection()
        import uuid
        from datetime import datetime, timezone
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO chat_messages (id, user_id, role, content, created_at) "
                "VALUES (?, ?, ?, ?, ?)",
                (str(uuid.uuid4()), "default", "system", "hello",
                 datetime.now(timezone.utc).isoformat()),
            )

    def test_wal_mode_enabled(self):
        init_db()
        conn = get_connection()
        mode = conn.execute("PRAGMA journal_mode").fetchone()
        assert mode[0] == "wal"


class TestSeedData:
    def test_default_user_created(self):
        init_db()
        conn = get_connection()
        user = conn.execute(
            "SELECT * FROM users_profile WHERE id = ?", (DEFAULT_USER_ID,)
        ).fetchone()
        assert user is not None
        assert user["cash_balance"] == DEFAULT_CASH_BALANCE

    def test_default_watchlist_seeded(self):
        init_db()
        conn = get_connection()
        rows = conn.execute(
            "SELECT ticker FROM watchlist WHERE user_id = ? ORDER BY ticker",
            (DEFAULT_USER_ID,),
        ).fetchall()
        tickers = [r["ticker"] for r in rows]
        assert sorted(tickers) == sorted(DEFAULT_TICKERS)

    def test_ten_watchlist_entries(self):
        init_db()
        conn = get_connection()
        count = conn.execute(
            "SELECT COUNT(*) as cnt FROM watchlist WHERE user_id = ?",
            (DEFAULT_USER_ID,),
        ).fetchone()
        assert count["cnt"] == 10

    def test_no_initial_positions(self):
        init_db()
        conn = get_connection()
        count = conn.execute("SELECT COUNT(*) as cnt FROM positions").fetchone()
        assert count["cnt"] == 0

    def test_no_initial_trades(self):
        init_db()
        conn = get_connection()
        count = conn.execute("SELECT COUNT(*) as cnt FROM trades").fetchone()
        assert count["cnt"] == 0

    def test_no_initial_chat_messages(self):
        init_db()
        conn = get_connection()
        count = conn.execute("SELECT COUNT(*) as cnt FROM chat_messages").fetchone()
        assert count["cnt"] == 0


class TestIdempotency:
    def test_double_init_no_duplicate_user(self):
        init_db()
        init_db(force=True)
        conn = get_connection()
        count = conn.execute("SELECT COUNT(*) as cnt FROM users_profile").fetchone()
        assert count["cnt"] == 1

    def test_double_init_no_duplicate_watchlist(self):
        init_db()
        init_db(force=True)
        conn = get_connection()
        count = conn.execute("SELECT COUNT(*) as cnt FROM watchlist").fetchone()
        assert count["cnt"] == 10

    def test_watchlist_unique_constraint(self):
        init_db()
        conn = get_connection()
        import uuid
        from datetime import datetime, timezone
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO watchlist (id, user_id, ticker, added_at) VALUES (?, ?, ?, ?)",
                (str(uuid.uuid4()), DEFAULT_USER_ID, "AAPL",
                 datetime.now(timezone.utc).isoformat()),
            )

    def test_positions_unique_constraint(self):
        init_db()
        conn = get_connection()
        import uuid
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc).isoformat()
        conn.execute(
            "INSERT INTO positions (id, user_id, ticker, quantity, avg_cost, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (str(uuid.uuid4()), DEFAULT_USER_ID, "AAPL", 10, 150.0, now),
        )
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO positions (id, user_id, ticker, quantity, avg_cost, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (str(uuid.uuid4()), DEFAULT_USER_ID, "AAPL", 5, 155.0, now),
            )
