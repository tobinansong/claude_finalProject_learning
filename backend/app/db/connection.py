"""SQLite connection management for FinAlly backend."""

import os
import sqlite3
import threading
from pathlib import Path

# Thread-local storage for connections
_local = threading.local()

# Default database path: <project_root>/db/finally.db
_DEFAULT_DB_DIR = Path(__file__).resolve().parent.parent.parent.parent / "db"

# Allow override via environment variable or explicit set
_db_path: str | None = None


def get_db_path() -> str:
    """Return the path to the SQLite database file."""
    if _db_path is not None:
        return _db_path

    db_dir = os.environ.get("FINALLY_DB_DIR", str(_DEFAULT_DB_DIR))
    Path(db_dir).mkdir(parents=True, exist_ok=True)
    return os.path.join(db_dir, "finally.db")


def set_db_path(path: str) -> None:
    """Override the database path (useful for testing)."""
    global _db_path
    _db_path = path


def get_connection() -> sqlite3.Connection:
    """Get a thread-local SQLite connection with WAL mode enabled.

    Returns the same connection for repeated calls on the same thread.
    """
    conn = getattr(_local, "connection", None)
    db_path = get_db_path()

    # Return existing connection if it's for the same database and still open
    if conn is not None:
        try:
            current_path = getattr(_local, "db_path", None)
            if current_path == db_path:
                conn.execute("SELECT 1")
                return conn
        except sqlite3.ProgrammingError:
            pass  # Connection was closed, create a new one

    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    _local.connection = conn
    _local.db_path = db_path
    return conn


def close_connection() -> None:
    """Close the thread-local connection if it exists."""
    conn = getattr(_local, "connection", None)
    if conn is not None:
        conn.close()
        _local.connection = None
        _local.db_path = None
