"""Lazy database initialization: create tables and seed default data."""

import uuid
from datetime import datetime, timezone

from app.db.connection import get_connection
from app.db.schema import CREATE_TABLES

DEFAULT_USER_ID = "default"
DEFAULT_CASH_BALANCE = 10000.0
DEFAULT_TICKERS = ["AAPL", "GOOGL", "MSFT", "AMZN", "TSLA", "NVDA", "META", "JPM", "V", "NFLX"]

_initialized = False


def init_db(force: bool = False) -> None:
    """Initialize the database: create tables if missing and seed default data.

    This is idempotent — safe to call multiple times. Uses IF NOT EXISTS for tables
    and checks for existing data before seeding.

    Args:
        force: If True, re-run initialization even if already called this process.
    """
    global _initialized
    if _initialized and not force:
        return

    conn = get_connection()
    _create_tables(conn)
    _seed_default_data(conn)
    _initialized = True


def _create_tables(conn) -> None:
    """Execute all CREATE TABLE IF NOT EXISTS statements."""
    for sql in CREATE_TABLES:
        conn.execute(sql)
    conn.commit()


def _seed_default_data(conn) -> None:
    """Seed default user profile and watchlist if not already present."""
    now = datetime.now(timezone.utc).isoformat()

    # Seed default user profile
    existing_user = conn.execute(
        "SELECT id FROM users_profile WHERE id = ?", (DEFAULT_USER_ID,)
    ).fetchone()
    if existing_user is None:
        conn.execute(
            "INSERT INTO users_profile (id, cash_balance, created_at) VALUES (?, ?, ?)",
            (DEFAULT_USER_ID, DEFAULT_CASH_BALANCE, now),
        )

    # Seed default watchlist
    for ticker in DEFAULT_TICKERS:
        existing = conn.execute(
            "SELECT id FROM watchlist WHERE user_id = ? AND ticker = ?",
            (DEFAULT_USER_ID, ticker),
        ).fetchone()
        if existing is None:
            conn.execute(
                "INSERT INTO watchlist (id, user_id, ticker, added_at) VALUES (?, ?, ?, ?)",
                (str(uuid.uuid4()), DEFAULT_USER_ID, ticker, now),
            )

    conn.commit()


def reset_initialized() -> None:
    """Reset the initialization flag (for testing)."""
    global _initialized
    _initialized = False
